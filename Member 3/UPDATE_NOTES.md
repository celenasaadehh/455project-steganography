
## Reveal › Inbox and Chat (added)

* **Inbox** (Reveal → Inbox → Received): protected pictures/texts delivered to the signed-in account. Each item can be revealed in place (no password), downloaded, or deleted. Only the chosen receiver can open or download it.
* **Sent** (Reveal → Inbox → Sent): what you protected for someone else, so you can **download it again** at any time and send it through WhatsApp or anywhere. Only the receiver can reveal it; the sender cannot.
* Hide now also stores an inbox copy for the receiver (falls back to "external only" if the inbox is full or the picture is over 12 MB, so sending never fails because of that). The file is still returned for download exactly as before.
* **Chat** (Reveal → Chat): plain messages between registered, verified accounts. Search needs 3+ characters; unread counts show on the tab, on the Reveal menu item and next to each conversation; 2000 characters per message, 30 messages per minute.
* New endpoints: `GET /api/auto/sent`, `GET|DELETE /api/auto/sent/<id>`, `GET /api/people?q=`, `GET /api/chat/threads`, `GET /api/chat/unread`, `GET|POST /api/chat/<user id>`. New table `chat_messages`; new column `automatic_messages.seen` (migrated automatically).
* Tests: `tests/test_inbox_chat.py`.
