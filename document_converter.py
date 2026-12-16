import base64
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent


MAX_DOCUMENT_SIZE = 10 * 1024 * 1024


class DocumentConversionError(RuntimeError):
    pass


async def convert_document_to_markdown(content: bytes, filename: str) -> str:
    if len(content) > MAX_DOCUMENT_SIZE:
        raise DocumentConversionError("The file exceeds the 10 MB conversion limit.")

    server_params = StdioServerParameters(command="markitdown-mcp", args=[])
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "convert_file",
                {
                    "file_content": base64.b64encode(content).decode("ascii"),
                    "filename": Path(filename).name,
                },
            )

    if result.isError:
        raise DocumentConversionError("MarkItDown could not convert this file.")

    response_text = "\n".join(
        item.text for item in result.content if isinstance(item, TextContent)
    )
    success_prefix = f"Successfully converted {Path(filename).name} to Markdown:\n\n"
    if response_text.startswith(success_prefix):
        response_text = response_text[len(success_prefix) :]
    if not response_text.strip():
        raise DocumentConversionError("The conversion returned an empty Markdown file.")

    return response_text
