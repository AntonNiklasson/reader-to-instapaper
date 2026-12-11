import copy
import json
import os
import unittest
from unittest.mock import patch

import sync


class ArchiveSyncTests(unittest.TestCase):
    def test_reader_archive_preview_retry_and_success(self):
        state = {'synced': {
            'sent': {'url': 'https://example.com'},
            'skipped': {'url': 'https://example.com', 'marked_only': True},
            'other': {'url': 'https://other.com'},
        }}
        page = (200, {}, json.dumps({'bookmarks': [
            {'id': 42, 'url': 'https://example.com', 'archived': False}
        ]}).encode())
        with patch.dict(os.environ, {'INSTAPAPER_ACCESS_TOKEN': 'test'}), patch.object(
            sync, 'fetch_reader_documents', return_value=[{'id': 'sent'}, {'id': 'skipped'}]
        ), patch.object(sync, 'save_state') as save:
            before = copy.deepcopy(state)
            with patch.object(sync, 'http', return_value=page) as http:
                sync.sync_reader_archives('test', state, True)
                self.assertEqual(http.call_count, 1)
                self.assertEqual(state, before)
                save.assert_not_called()
            with patch.object(sync, 'http', side_effect=[page, (500, {}, b'')]):
                self.assertEqual(sync.sync_reader_archives('test', state), 1)
                self.assertEqual(state, before)
            with patch.object(sync, 'http', side_effect=[page, (200, {}, b'{}')]) as http:
                self.assertEqual(sync.sync_reader_archives('test', state), 0)
                req = http.call_args.args[0]
                self.assertTrue(req.full_url.endswith('/42/move'))
                self.assertEqual(json.loads(req.data), {'section': 'archive'})
                self.assertIn('archived_in_instapaper_at', state['synced']['sent'])
                self.assertNotIn('archived_in_instapaper_at', state['synced']['skipped'])
            with patch.object(sync, 'http') as http:
                sync.sync_reader_archives('test', state)
                http.assert_not_called()


if __name__ == '__main__':
    unittest.main()
