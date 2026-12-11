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


class LikesAndDeletionsTests(unittest.TestCase):
    def run_sync(self, state, page, responses=(), dry_run=False):
        with patch.dict(os.environ, {'INSTAPAPER_ACCESS_TOKEN': 'test'}), patch.object(
            sync, 'http', side_effect=[(200, {}, json.dumps(page).encode()), *responses]
        ) as http, patch.object(sync, 'save_state'), patch.object(sync.time, 'sleep'):
            result = sync.sync_likes_and_deletions('test', state, dry_run)
            return result, http

    def test_explicit_delete_only_and_retry(self):
        state = {'synced': {
            'known': {'url': 'https://a', 'instapaper_id': 10},
            'missing': {'url': 'https://b'},
            'skipped': {'url': 'https://c', 'instapaper_id': 11, 'marked_only': True},
        }}
        page = {'bookmarks': [], 'deleted_ids': [10, 11]}
        before = copy.deepcopy(state)
        self.run_sync(state, page, dry_run=True)
        self.assertEqual(state, before)
        result, _ = self.run_sync(state, page, [(500, {}, b'')])
        self.assertEqual(result, 1)
        self.assertEqual(state, before)
        result, http = self.run_sync(state, page, [(204, {}, b'')])
        self.assertEqual(result, 0)
        self.assertEqual(http.call_args.args[0].method, 'DELETE')
        self.assertIn('deleted_in_reader_at', state['synced']['known'])
        self.assertNotIn('deleted_in_reader_at', state['synced']['missing'])
        self.assertNotIn('deleted_in_reader_at', state['synced']['skipped'])
        _, http = self.run_sync(state, page)
        self.assertEqual(http.call_count, 1)

    def test_like_preserves_tags_and_dry_run_state(self):
        state = {'synced': {'known': {'url': 'https://a'}}}
        page = {'bookmarks': [{'id': 10, 'url': 'https://a', 'liked': True}]}
        before = copy.deepcopy(state)
        self.run_sync(state, page, dry_run=True)
        self.assertEqual(state, before)
        read = (200, {}, json.dumps({'results': [{'tags': {'work': {'name': 'Work'}}}]}).encode())
        _, http = self.run_sync(state, page, [read, (200, {}, b'{}')])
        self.assertEqual(json.loads(http.call_args.args[0].data), {'tags': ['Work', 'liked']})
        self.assertEqual(state['synced']['known']['instapaper_id'], 10)
        self.assertIn('liked_in_reader_at', state['synced']['known'])
        _, http = self.run_sync(state, page)
        self.assertEqual(http.call_count, 1)


if __name__ == '__main__':
    unittest.main()
