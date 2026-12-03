from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ARCHIVE_DIR = BASE_DIR / "archives"

import database


def conversation_to_markdown(conversation):

    lines = [
        f"# {conversation['title']}",
        "",
        f"**Conversation ID:** {conversation['id']}",
        f"**Provider:** {conversation['provider']}",
        f"**Model:** {conversation['model']}",
        f"**Created:** {conversation['created_at']}",
        f"**Last Updated:** {conversation['updated_at']}",
        "",
        "---",
        ""
    ]

    for message in conversation["messages"]:

        role = message["role"].capitalize()
        timestamp = message["created_at"]

        lines.extend([
            f"## {role}",
            "",
            f"*{timestamp}*",
            "",
            message["content"],
            "",
            "---",
            ""
        ])

    return "\n".join(lines)

def export_conversation(conversation_id):

    conversation = database.get_conversation(conversation_id)

    if conversation is None:
        return None

    markdown_content = conversation_to_markdown(conversation)

    file_path = ARCHIVE_DIR / f"{conversation_id}.md"

    file_path.write_text(markdown_content, encoding="utf-8")

    return file_path
def export_all_conversations():

    conversations = database.list_conversations()

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    exported = 0
    failed = 0

    for conversation in conversations:

        conversation_id = conversation["id"]

        try:
            file_path = export_conversation(conversation_id)

            if file_path is not None:
                exported += 1
            else:
                failed += 1

        except Exception as error:
            print(
                f"Archive export failed for "
                f"{conversation_id}: {error}"
            )
            failed += 1

    return {
        "total_conversations": len(conversations),
        "exported": exported,
        "failed": failed
    }