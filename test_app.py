import unittest
import tempfile
from pathlib import Path

import database
from app import app


class PlayerJournalTests(unittest.TestCase):

    def setUp(self):

        original_database = database.DATABASE_NAME

        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.addCleanup(
            setattr,
            database,
            "DATABASE_NAME",
            original_database
        )

        database.DATABASE_NAME = str(
            Path(self.temp_dir.name) / "test.db"
        )

        database.initialize_database()

        app.config["TESTING"] = True
        self.client = app.test_client()

    def _scope(self, user_id="102",
               guild_id="10001", campaign_id=1):

        return {
            "discord_user_id": user_id,
            "discord_guild_id": guild_id,
            "campaign_id": campaign_id
        }

    def _create_entry(self, title="Hidden Passage",
                      content="We discovered a hidden passage.",
                      user_id="102",
                      guild_id="10001",
                      campaign_id=1):

        payload = self._scope(
            user_id, guild_id, campaign_id
        )

        payload["title"] = title
        payload["content"] = content

        response = self.client.post(
            "/entries",
            json=payload
        )

        self.assertEqual(response.status_code, 201)

        return response.get_json()["entry_id"]

    def _get_entry(self, entry_id,
                   user_id="102",
                   guild_id="10001",
                   campaign_id=1):

        response = self.client.get(
            f"/entries/{entry_id}",
            query_string=self._scope(
                user_id, guild_id, campaign_id
            )
        )

        self.assertEqual(response.status_code, 200)

        return response.get_json()["entry"]
    
    def test_health(self):

        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["status"],
            "online"
        )

    def test_create_entry(self):

        entry_id = self._create_entry()

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["title"], "Hidden Passage")

        self.assertEqual(
            entry["content"],
            "We discovered a hidden passage."
        )

        self.assertEqual(entry["discord_user_id"], "102")
        self.assertEqual(entry["discord_guild_id"], "10001")
        self.assertEqual(entry["campaign_id"], 1)

        self.assertIsNotNone(entry["created_at"])
        self.assertIsNotNone(entry["updated_at"])

    def test_create_entry_empty_title(self):

        payload = self._scope()
        payload.update(title="   ", content="Test content")

        response = self.client.post(
            "/entries", json=payload
        )

        self.assertEqual(response.status_code, 400)

    def test_create_entry_empty_content(self):

        payload = self._scope()
        payload.update(title="Test title", content="   ")

        response = self.client.post(
            "/entries", json=payload
        )

        self.assertEqual(response.status_code, 400)

    def test_create_entry_missing_user(self):

        payload = self._scope()
        del payload["discord_user_id"]

        payload.update(
            title="Test title",
            content="Test content"
        )

        response = self.client.post(
            "/entries", json=payload
        )

        self.assertEqual(response.status_code, 400)

    def test_create_entry_missing_guild(self):

        payload = self._scope()
        del payload["discord_guild_id"]

        payload.update(
            title="Test title",
            content="Test content"
        )

        response = self.client.post(
            "/entries", json=payload
        )

        self.assertEqual(response.status_code, 400)

    def test_create_entry_invalid_campaign(self):

        for campaign_id in [0, -1, "invalid", True, None]:

            with self.subTest(campaign_id=campaign_id):

                payload = self._scope(
                    campaign_id=campaign_id
                )

                payload.update(
                    title="Test title",
                    content="Test content"
                )

                response = self.client.post(
                    "/entries", json=payload
                )

                self.assertEqual(response.status_code, 400)

    def test_create_entry_invalid_data_types(self):

        for title, content in [
            (123, "Valid content"),
            ("Valid title", 123),
            (None, "Valid content"),
            ("Valid title", None)
        ]:

            with self.subTest(title=title, content=content):

                payload = self._scope()

                payload.update(
                    title=title,
                    content=content
                )

                response = self.client.post(
                    "/entries", json=payload
                )

                self.assertEqual(response.status_code, 400)

    def test_create_entry_invalid_json(self):

        response = self.client.post(
            "/entries",
            data="invalid json",
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

    def test_get_entry(self):

        entry_id = self._create_entry()

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["entry_id"], entry_id)
        self.assertEqual(entry["title"], "Hidden Passage")

    def test_get_entry_wrong_owner(self):

        entry_id = self._create_entry()

        response = self.client.get(
            f"/entries/{entry_id}",
            query_string=self._scope(user_id="103")
        )

        self.assertEqual(response.status_code, 404)

    def test_get_entry_wrong_guild(self):

        entry_id = self._create_entry()

        response = self.client.get(
            f"/entries/{entry_id}",
            query_string=self._scope(guild_id="10002")
        )

        self.assertEqual(response.status_code, 404)

    def test_get_entry_wrong_campaign(self):

        entry_id = self._create_entry()

        response = self.client.get(
            f"/entries/{entry_id}",
            query_string=self._scope(campaign_id=2)
        )

        self.assertEqual(response.status_code, 404)

    def test_get_entry_nonexistent(self):

        response = self.client.get(
            "/entries/9999",
            query_string=self._scope()
        )

        self.assertEqual(response.status_code, 404)

    def test_list_entries(self):

        first_id = self._create_entry(
            title="First Entry"
        )

        second_id = self._create_entry(
            title="Second Entry"
        )

        response = self.client.get(
            "/entries",
            query_string=self._scope()
        )

        self.assertEqual(response.status_code, 200)

        entries = response.get_json()["entries"]

        self.assertEqual(len(entries), 2)

        self.assertEqual(
            [entry["entry_id"] for entry in entries],
            [second_id, first_id]
        )

    def test_list_entries_empty(self):

        response = self.client.get(
            "/entries",
            query_string=self._scope()
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["entries"],
            []
        )

    def test_list_entries_owner_isolation(self):

        alice_id = self._create_entry(user_id="102")

        self._create_entry(user_id="103")

        response = self.client.get(
            "/entries",
            query_string=self._scope(user_id="102")
        )

        self.assertEqual(response.status_code, 200)

        entries = response.get_json()["entries"]

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], alice_id)

    def test_list_entries_guild_isolation(self):

        entry_id = self._create_entry(
            guild_id="10001"
        )

        self._create_entry(guild_id="10002")

        response = self.client.get(
            "/entries",
            query_string=self._scope(guild_id="10001")
        )

        self.assertEqual(response.status_code, 200)

        entries = response.get_json()["entries"]

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], entry_id)

    def test_list_entries_campaign_isolation(self):

        entry_id = self._create_entry(campaign_id=1)

        self._create_entry(campaign_id=2)

        response = self.client.get(
            "/entries",
            query_string=self._scope(campaign_id=1)
        )

        self.assertEqual(response.status_code, 200)

        entries = response.get_json()["entries"]

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], entry_id)

    def test_update_entry_title(self):

        entry_id = self._create_entry()

        payload = self._scope()
        payload["title"] = "Updated Title"

        response = self.client.patch(
            f"/entries/{entry_id}",
            json=payload
        )

        self.assertEqual(response.status_code, 200)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["title"], "Updated Title")
        self.assertEqual(
            entry["content"],
            "We discovered a hidden passage."
        )

    def test_update_entry_content(self):

        entry_id = self._create_entry()

        payload = self._scope()
        payload["content"] = "Updated content."

        response = self.client.patch(
            f"/entries/{entry_id}",
            json=payload
        )

        self.assertEqual(response.status_code, 200)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["title"], "Hidden Passage")
        self.assertEqual(entry["content"], "Updated content.")

    def test_update_entry_both_fields(self):

        entry_id = self._create_entry()

        payload = self._scope()
        payload.update(
            title="New Title",
            content="New content."
        )

        response = self.client.patch(
            f"/entries/{entry_id}",
            json=payload
        )

        self.assertEqual(response.status_code, 200)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["title"], "New Title")
        self.assertEqual(entry["content"], "New content.")

    def test_update_entry_no_changes(self):

        entry_id = self._create_entry()

        response = self.client.patch(
            f"/entries/{entry_id}",
            json=self._scope()
        )

        self.assertEqual(response.status_code, 400)

    def test_update_entry_invalid_fields(self):

        entry_id = self._create_entry()

        for changes in [
            {"title": ""},
            {"content": "   "},
            {"title": 123},
            {"content": 123}
        ]:

            with self.subTest(changes=changes):

                payload = self._scope()
                payload.update(changes)

                response = self.client.patch(
                    f"/entries/{entry_id}",
                    json=payload
                )

                self.assertEqual(response.status_code, 400)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["title"], "Hidden Passage")
        self.assertEqual(
            entry["content"],
            "We discovered a hidden passage."
        )

    def test_update_entry_wrong_owner(self):

        entry_id = self._create_entry()

        payload = self._scope(user_id="103")
        payload["title"] = "Unauthorized Update"

        response = self.client.patch(
            f"/entries/{entry_id}",
            json=payload
        )

        self.assertEqual(response.status_code, 404)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["title"], "Hidden Passage")

    def test_update_entry_scope_isolation(self):

        entry_id = self._create_entry()

        for scope in [
            self._scope(guild_id="10002"),
            self._scope(campaign_id=2)
        ]:

            with self.subTest(scope=scope):

                scope["title"] = "Unauthorized Update"

                response = self.client.patch(
                    f"/entries/{entry_id}",
                    json=scope
                )

                self.assertEqual(response.status_code, 404)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["title"], "Hidden Passage")

    def test_update_entry_nonexistent(self):

        payload = self._scope()
        payload["title"] = "New Title"

        response = self.client.patch(
            "/entries/9999",
            json=payload
        )

        self.assertEqual(response.status_code, 404)

    def test_delete_entry(self):

        entry_id = self._create_entry()

        response = self.client.delete(
            f"/entries/{entry_id}",
            query_string=self._scope()
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f"/entries/{entry_id}",
            query_string=self._scope()
        )

        self.assertEqual(response.status_code, 404)

    def test_delete_entry_wrong_owner(self):

        entry_id = self._create_entry()

        response = self.client.delete(
            f"/entries/{entry_id}",
            query_string=self._scope(user_id="103")
        )

        self.assertEqual(response.status_code, 404)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["entry_id"], entry_id)

    def test_delete_entry_wrong_guild(self):

        entry_id = self._create_entry()

        response = self.client.delete(
            f"/entries/{entry_id}",
            query_string=self._scope(guild_id="10002")
        )

        self.assertEqual(response.status_code, 404)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["entry_id"], entry_id)

    def test_delete_entry_wrong_campaign(self):

        entry_id = self._create_entry()

        response = self.client.delete(
            f"/entries/{entry_id}",
            query_string=self._scope(campaign_id=2)
        )

        self.assertEqual(response.status_code, 404)

        entry = self._get_entry(entry_id)

        self.assertEqual(entry["entry_id"], entry_id)

    def test_delete_entry_nonexistent(self):

        response = self.client.delete(
            "/entries/9999",
            query_string=self._scope()
        )

        self.assertEqual(response.status_code, 404)

    def _search_entries(self, keyword,
                        user_id="102",
                        guild_id="10001",
                        campaign_id=1):

        params = self._scope(
            user_id, guild_id, campaign_id
        )

        params["keyword"] = keyword

        response = self.client.get(
            "/entries/search",
            query_string=params
        )

        self.assertEqual(response.status_code, 200)

        return response.get_json()["entries"]
    
    def test_search_entries_by_title(self):

        entry_id = self._create_entry(
            title="Ancient Castle",
            content="We found a mysterious location."
        )

        self._create_entry(
            title="Missing Villagers",
            content="Three villagers disappeared."
        )

        entries = self._search_entries("castle")

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], entry_id)

    def test_search_entries_by_content(self):

        entry_id = self._create_entry(
            title="Session Notes",
            content="We discovered an abandoned windmill."
        )

        entries = self._search_entries("windmill")

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], entry_id)

    def test_search_entries_case_insensitive(self):

        entry_id = self._create_entry(
            title="Ancient Castle"
        )

        entries = self._search_entries("CASTLE")

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], entry_id)

    def test_search_entries_no_matches(self):

        self._create_entry()

        entries = self._search_entries("dragon")

        self.assertEqual(entries, [])

    def test_search_entries_owner_isolation(self):

        entry_id = self._create_entry(
            title="Castle Notes",
            user_id="102"
        )

        self._create_entry(
            title="Castle Notes",
            user_id="103"
        )

        entries = self._search_entries(
            "castle",
            user_id="102"
        )

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], entry_id)

    def test_search_entries_scope_isolation(self):

        entry_id = self._create_entry(
            title="Castle Notes",
            guild_id="10001",
            campaign_id=1
        )

        self._create_entry(
            title="Castle Notes",
            guild_id="10002",
            campaign_id=1
        )

        self._create_entry(
            title="Castle Notes",
            guild_id="10001",
            campaign_id=2
        )

        entries = self._search_entries(
            "castle",
            guild_id="10001",
            campaign_id=1
        )

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], entry_id)

    def test_search_entries_invalid_keyword(self):

        for keyword in [None, "", "   "]:

            with self.subTest(keyword=keyword):

                params = self._scope()

                if keyword is not None:
                    params["keyword"] = keyword

                response = self.client.get(
                    "/entries/search",
                    query_string=params
                )

                self.assertEqual(response.status_code, 400)

    def test_search_entries_literal_characters(self):

        percent_id = self._create_entry(
            title="Quest Progress",
            content="We are 50% finished."
        )

        underscore_id = self._create_entry(
            title="Secret_Code",
            content="A mysterious inscription."
        )

        self._create_entry(
            title="Ordinary Notes",
            content="Nothing unusual happened."
        )

        entries = self._search_entries("%")

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], percent_id)

        entries = self._search_entries("_")

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_id"], underscore_id)

if __name__ == "__main__":
    unittest.main()