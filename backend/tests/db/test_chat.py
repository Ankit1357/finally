"""Tests for the chat_messages repository functions."""

from app.db import add_chat_message, list_recent_chat_messages


class TestChatMessages:
    def test_add_user_message_no_actions(self, db):
        msg = add_chat_message("user", "buy 10 apple")
        assert msg.role == "user"
        assert msg.content == "buy 10 apple"
        assert msg.actions is None

    def test_add_assistant_message_with_actions(self, db):
        msg = add_chat_message("assistant", "Bought 10 AAPL.", actions='{"trades": []}')
        assert msg.role == "assistant"
        assert msg.actions == '{"trades": []}'

    def test_recent_returns_ascending(self, db):
        add_chat_message("user", "one")
        add_chat_message("assistant", "two")
        add_chat_message("user", "three")
        contents = [m.content for m in list_recent_chat_messages()]
        assert contents == ["one", "two", "three"]

    def test_recent_caps_and_keeps_ascending(self, db):
        for i in range(30):
            add_chat_message("user", f"msg{i}")
        recent = list_recent_chat_messages(limit=20)
        assert len(recent) == 20
        # The last 20 (msg10..msg29), oldest-first.
        assert recent[0].content == "msg10"
        assert recent[-1].content == "msg29"

    def test_default_limit_is_20(self, db):
        for i in range(25):
            add_chat_message("user", f"msg{i}")
        assert len(list_recent_chat_messages()) == 20
