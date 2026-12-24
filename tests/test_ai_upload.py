from unittest.mock import MagicMock
from ai.vector_store import delete_remote_file, upload_markdown_file


def test_openai_upload_and_delete_with_mock_client(tmp_path):
    sample = tmp_path / "sample-guide.md"
    sample.write_text("# Sample Guide\n\nOpen settings to configure.", encoding="utf-8")

    mock_client = MagicMock()
    mock_client.vector_stores.files.upload_and_poll.return_value = MagicMock(id="file-abc123")

    file_id = upload_markdown_file(sample, client=mock_client, vector_store_id="vs_test123")
    assert file_id == "file-abc123"
    mock_client.vector_stores.files.upload_and_poll.assert_called_once()

    delete_remote_file(file_id, client=mock_client, vector_store_id="vs_test123")
    mock_client.vector_stores.files.delete.assert_called_once_with(
        vector_store_id="vs_test123",
        file_id="file-abc123",
    )
