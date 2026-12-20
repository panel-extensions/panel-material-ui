#!/usr/bin/env python3
"""
Test script for FileInput chunked upload functionality.
This script tests both legacy (small files) and chunked (large files) upload paths.
"""

import sys
import pytest

from panel_material_ui.widgets.input import FileInput

import base64
import pytest

from pathlib import Path

from panel_material_ui.widgets import FileInput
from panel_material_ui.layout import Column
from panel.pane import Markdown
from panel.widgets import Tabulator

@pytest.mark.from_panel
def test_file_input(document, comm):
    file_input = FileInput(accept='.txt')

    file_input._process_events({'mime_type': 'text/plain', 'value': 'U29tZSB0ZXh0Cg==', 'filename': 'testfile'})
    assert file_input.value == b'Some text\n'
    assert file_input.mime_type == 'text/plain'
    assert file_input.accept == '.txt'
    assert file_input.filename == 'testfile'


def test_file_input_view():
    """Test the view method of FileInput widget."""
    file_input = FileInput(accept='.txt,.csv')

    # When no files are uploaded, the view should be invisible
    view = file_input.view()
    assert not view().visible

    # When custom layout is provided, it should be used
    view_with_layout = file_input.view(layout=Column)
    assert isinstance(view_with_layout(), Column)

    # Test view with uploaded file
    csv_content = "name,value\ntest1,10\ntest2,20\n"
    csv_bytes = csv_content.encode('utf-8')
    csv_b64 = base64.b64encode(csv_bytes).decode('utf-8')

    file_input._process_events({
        'mime_type': 'text/csv',
        'value': csv_b64,
        'filename': 'test.csv'
    })

    view_with_file = file_input.view()
    result = view_with_file()
    assert result.label == 'test.csv'
    assert isinstance(result, Tabulator)
    assert result.value.to_csv(index=False, lineterminator='\n')==csv_content

    # Test object_if_no_value parameter
    fallback_component = Markdown("No files uploaded")
    view_with_fallback = file_input.view(object_if_no_value=fallback_component)
    file_input.clear()
    fallback_result = view_with_fallback()
    assert fallback_result is fallback_component


def test_file_input_view_multiple():
    """Test the view method of FileInput with multiple=True."""
    file_input = FileInput(multiple=True, accept='.txt,.csv')
    file_view = file_input.view(layout=Column)

    # Test view with uploaded files
    csv_content = "name,value\ntest1,10\ntest2,20\n"
    csv_bytes = csv_content.encode('utf-8')
    csv_b64 = base64.b64encode(csv_bytes).decode('utf-8')

    file_input._process_events({
        'mime_type': ['text/csv']*2,
        'value': [csv_b64]*2,
        'filename': ['test0.csv', 'test1.csv']
    })

    result = file_view()
    assert isinstance(result, Column)

    result_0 = result[0]
    assert result_0.label == 'test0.csv'
    assert isinstance(result_0, Tabulator)
    assert result_0.value.to_csv(index=False, lineterminator='\n')==csv_content

    result_1 = result[1]
    assert result_1.label == 'test1.csv'
    assert isinstance(result_1, Tabulator)
    assert result_1.value.to_csv(index=False, lineterminator='\n')==csv_content

@pytest.mark.from_panel
def test_file_input_save_one_file(document, comm, tmpdir):
    file_input = FileInput(accept='.txt')

    file_input._process_events({'mime_type': 'text/plain', 'value': 'U29tZSB0ZXh0Cg==', 'filename': 'testfile'})

    fpath = Path(tmpdir) / 'out.txt'
    file_input.save(str(fpath))

    assert fpath.exists()
    content = fpath.read_text()
    assert content == 'Some text\n'

def test_file_input_initialization():
    """Test FileInput widget initialization with chunking parameters."""
    # Test default parameters
    widget = FileInput()
    assert widget.chunk_size == 10 * 1024 * 1024  # 10MB default
    assert widget.max_file_size is None
    assert widget.max_total_file_size is None
    assert hasattr(widget, '_file_buffer')
    assert widget._file_buffer == {}

    # Test custom parameters
    widget = FileInput(
        chunk_size=5 * 1024 * 1024,  # 5MB
        max_file_size=100 * 1024 * 1024,  # 100MB
        max_total_file_size=500 * 1024 * 1024  # 500MB
    )
    assert widget.chunk_size == 5 * 1024 * 1024
    assert widget.max_file_size == 100 * 1024 * 1024
    assert widget.max_total_file_size == 500 * 1024 * 1024


def test_chunk_processing():
    """Test the chunk processing functionality."""
    widget = FileInput()

    # Simulate a small file upload in chunks
    test_data = b"Hello, this is a test file content for chunked upload testing!"
    filename = "test.txt"
    mime_type = "text/plain"

    # Split into 2 chunks
    chunk_size = len(test_data) // 2
    chunk1 = test_data[:chunk_size]
    chunk2 = test_data[chunk_size:]

    # Process chunk 1
    msg1 = {
        "name": filename,
        "chunk": 1,
        "total_chunks": 2,
        "mime_type": mime_type,
        "data": chunk1
    }
    widget._process_chunk(msg1)

    # Check that file buffer is initialized
    assert filename in widget._file_buffer
    assert widget._file_buffer[filename]["total_chunks"] == 2
    assert 1 in widget._file_buffer[filename]["chunks"]
    assert len(widget._buffer) == 0  # File not complete yet

    # Process chunk 2
    msg2 = {
        "name": filename,
        "chunk": 2,
        "total_chunks": 2,
        "mime_type": mime_type,
        "data": chunk2
    }
    widget._process_chunk(msg2)

    # Check that file is complete and added to buffer
    assert filename not in widget._file_buffer  # Should be cleaned up
    assert len(widget._buffer) == 1
    assert widget._buffer[0]["filename"] == filename
    assert widget._buffer[0]["mime_type"] == mime_type
    assert widget._buffer[0]["value"] == test_data


def test_multiple_files():
    """Test handling multiple files in chunks."""
    print("\nTesting multiple file upload...")

    widget = FileInput()

    # File 1
    data1 = b"Content of first file"
    msg1 = {
        "name": "file1.txt",
        "chunk": 1,
        "total_chunks": 1,
        "mime_type": "text/plain",
        "data": data1
    }

    # File 2
    data2 = b"Content of second file"
    msg2 = {
        "name": "file2.txt",
        "chunk": 1,
        "total_chunks": 1,
        "mime_type": "text/plain",
        "data": data2
    }

    widget._process_chunk(msg1)
    widget._process_chunk(msg2)

    # Check both files were processed
    assert len(widget._buffer) == 2
    filenames = [item["filename"] for item in widget._buffer]
    assert "file1.txt" in filenames
    assert "file2.txt" in filenames
    print("  ✓ Multiple files handled correctly")


def test_incomplete_chunks():
    """Test handling of incomplete chunk sequences."""
    print("\nTesting incomplete chunk handling...")

    widget = FileInput()

    # Send only first chunk of a 2-chunk file
    msg = {
        "name": "incomplete.txt",
        "chunk": 1,
        "total_chunks": 2,
        "mime_type": "text/plain",
        "data": b"First chunk"
    }

    widget._process_chunk(msg)

    # Check that file is not yet complete
    assert "incomplete.txt" in widget._file_buffer
    assert len(widget._buffer) == 0  # No complete files yet
    print("  ✓ Incomplete chunk sequence handled correctly")


def run_all_tests():
    """Run all tests."""
    print("🧪 Running FileInput chunked upload tests...\n")

    try:
        test_size_parsing()
        test_file_input_initialization()
        test_chunk_processing()
        test_arraybuffer_handling()
        test_base64_handling()
        test_legacy_upload_handling()
        test_multiple_files()
        test_incomplete_chunks()

        print("\n✅ All tests passed!")
        return True

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)


def test_handle_msg_error_clears_buffers():
    widget = FileInput()
    widget._handle_msg({"type": "status", "status": "initializing"})
    widget._process_chunk({"name": "a.txt", "chunk": 1, "total_chunks": 2, "mime_type": "text/plain", "data": b"ab"})
    widget._process_chunk({"name": "b.txt", "chunk": 1, "total_chunks": 1, "mime_type": "text/plain", "data": b"cd"})
    assert widget._file_buffer and widget._buffer

    widget._handle_msg({"type": "status", "status": "error", "error": "too large"})
    assert widget._file_buffer == {}
    assert widget._buffer == []
    assert widget.value is None


def test_handle_msg_initializing_resets_stale_buffers():
    widget = FileInput()
    widget._process_chunk({"name": "stale.txt", "chunk": 1, "total_chunks": 2, "mime_type": "text/plain", "data": b"x"})
    widget._handle_msg({"type": "status", "status": "initializing"})
    widget._process_chunk({"name": "stale.txt", "chunk": 1, "total_chunks": 1, "mime_type": "text/plain", "data": b"new"})
    widget._handle_msg({"type": "status", "status": "finished"})
    assert widget.value == b"new"


def test_chunks_with_same_basename_are_kept_apart():
    widget = FileInput(directory=True)
    widget._handle_msg({"type": "status", "status": "initializing"})
    for index, (first, second) in enumerate([(b"a1", b"a2"), (b"b1", b"b2")]):
        widget._process_chunk({"name": "data.csv", "index": index, "chunk": 1, "total_chunks": 2, "mime_type": "text/csv", "data": first})
    for index, (first, second) in enumerate([(b"a1", b"a2"), (b"b1", b"b2")]):
        widget._process_chunk({"name": "data.csv", "index": index, "chunk": 2, "total_chunks": 2, "mime_type": "text/csv", "data": second})
    widget._handle_msg({"type": "status", "status": "finished"})
    assert widget.value == [b"a1a2", b"b1b2"]
    assert widget.filename == ["data.csv", "data.csv"]


def test_empty_file_chunk():
    widget = FileInput()
    widget._handle_msg({"type": "status", "status": "initializing"})
    widget._process_chunk({"name": "empty.txt", "index": 0, "chunk": 1, "total_chunks": 1, "mime_type": "text/plain", "data": b""})
    widget._handle_msg({"type": "status", "status": "finished"})
    assert widget.value == b""
    assert widget.filename == "empty.txt"


def _chunk(name="a.bin", chunk=1, total_chunks=1, data=b"", **kwargs):
    return {
        "type": "status", "status": "upload_event", "name": name, "chunk": chunk,
        "total_chunks": total_chunks, "mime_type": "application/octet-stream",
        "data": data, **kwargs,
    }


def _upload_widget(**params):
    widget = FileInput(**params)
    sent = []
    widget._send_msg = sent.append
    widget._handle_msg({"type": "status", "status": "initializing"})
    return widget, sent


@pytest.mark.parametrize("params, chunks", [
    # A single file larger than max_file_size
    ({"max_file_size": 10}, [_chunk(data=b"x" * 11)]),
    # A file growing past max_file_size over several chunks
    ({"max_file_size": 10, "chunk_size": 4}, [_chunk(chunk=i, total_chunks=3, data=b"x" * 4) for i in (1, 2, 3)]),
    # Files together larger than max_total_file_size
    ({"max_total_file_size": 10}, [_chunk(name=f"{i}.bin", index=i, data=b"x" * 6) for i in range(2)]),
    # Never-finished files together larger than max_total_file_size
    ({"max_total_file_size": 10, "chunk_size": 6}, [_chunk(name=f"{i}.bin", index=i, total_chunks=2, data=b"x" * 6) for i in range(2)]),
    # More chunks than max_file_size / chunk_size allows
    ({"max_file_size": 10, "chunk_size": 5}, [_chunk(total_chunks=3, data=b"x")]),
    ({"max_total_file_size": 10, "chunk_size": 5}, [_chunk(total_chunks=3, data=b"x")]),
    # Chunk numbers outside 1..total_chunks
    ({}, [_chunk(chunk=0, total_chunks=2, data=b"x")]),
    ({}, [_chunk(chunk=3, total_chunks=2, data=b"x")]),
    ({}, [_chunk(total_chunks=0, data=b"x")]),
    # total_chunks changing between chunks of one file
    ({}, [_chunk(chunk=1, total_chunks=2, data=b"x"), _chunk(chunk=2, total_chunks=3, data=b"x")]),
    # Malformed fields; an integer payload would otherwise allocate bytes(n)
    ({}, [_chunk(data=10**9)]),
    ({}, [_chunk(data="text")]),
    ({}, [_chunk(chunk="1", data=b"x")]),
    ({}, [_chunk(chunk=1.0, data=b"x")]),
    ({}, [_chunk(chunk=True, data=b"x")]),
    ({}, [_chunk(total_chunks=None, data=b"x")]),
    ({}, [_chunk(name=None, data=b"x")]),
    ({}, [_chunk(index="0", data=b"x")]),
    ({}, [{"type": "status", "status": "upload_event"}]),
])
def test_upload_rejected_on_server(params, chunks):
    widget, sent = _upload_widget(**params)
    widget.value = b"previous"
    for msg in chunks:
        widget._handle_msg(msg)

    assert widget._file_buffer == {}
    assert widget._buffer == []
    assert widget._upload_size == 0
    assert len(sent) == 1
    assert sent[0]["status"] == "error"
    assert sent[0]["error"]

    # The rest of the rejected upload is ignored and does not touch value
    widget._handle_msg(_chunk(name="late.bin", data=b"y"))
    widget._handle_msg({"type": "status", "status": "finished"})
    assert widget._buffer == []
    assert widget.value == b"previous"
    assert len(sent) == 1


def test_upload_within_limits_succeeds():
    widget, sent = _upload_widget(max_file_size=10, max_total_file_size=16, chunk_size=4, multiple=True)
    for i, part in enumerate([b"abcd", b"efgh", b"ij"], start=1):
        widget._handle_msg(_chunk(name="a.bin", index=0, chunk=i, total_chunks=3, data=part))
    widget._handle_msg(_chunk(name="b.bin", index=1, data=bytearray(b"klmnop")))
    widget._handle_msg({"type": "status", "status": "finished"})

    assert sent == [{"status": "finished"}]
    assert widget.value == [b"abcdefghij", b"klmnop"]
    assert widget.filename == ["a.bin", "b.bin"]
    assert widget._upload_size == 0


def test_resent_chunk_is_counted_once():
    widget, sent = _upload_widget(max_file_size=8, chunk_size=4)
    for _ in range(3):
        widget._handle_msg(_chunk(chunk=1, total_chunks=2, data=memoryview(b"abcd")))
    widget._handle_msg(_chunk(chunk=2, total_chunks=2, data=b"efgh"))
    widget._handle_msg({"type": "status", "status": "finished"})

    assert sent == [{"status": "finished"}]
    assert widget.value == b"abcdefgh"


def test_upload_after_rejection_succeeds():
    widget, sent = _upload_widget(max_file_size=4)
    widget._handle_msg(_chunk(data=b"too large"))
    assert sent[-1]["status"] == "error"

    widget._handle_msg({"type": "status", "status": "initializing"})
    widget._handle_msg(_chunk(data=b"ok"))
    widget._handle_msg({"type": "status", "status": "finished"})
    assert sent[-1] == {"status": "finished"}
    assert widget.value == b"ok"


def test_upload_size_does_not_carry_over_between_uploads():
    widget, sent = _upload_widget(max_total_file_size=4)
    for data in (b"abc", b"def"):
        widget._handle_msg({"type": "status", "status": "initializing"})
        widget._handle_msg(_chunk(data=data))
        widget._handle_msg({"type": "status", "status": "finished"})
        assert widget.value == data
    assert sent == [{"status": "finished"}] * 2
