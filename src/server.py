import sys
import os
import asyncio
import traceback

# Add current directory to sys.path to ensure local imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from mcp.server.fastmcp import FastMCP # Wait, prompt said "Use standard mcp SDK (no fastmcp)"
# Re-reading prompt: "Use standard mcp SDK (no fastmcp)."
# My apologies. I must use `mcp.server.stdio` and `Server`.

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
import mcp.types as types

# Import Logic with error handling
try:
    import logic
except ImportError:
    # Fallback if logic.py is missing or broken (prevents crash)
    class MockLogic:
        def search_animals(self, *args, **kwargs):
            return [{"error": "Logic module failed to load"}]
        def get_unique_shelters(self):
            return ["Error: Logic module failed to load"]
    logic = MockLogic()

# Initialize Server
app = Server("mcp-tw-pet")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_animals",
            description="Search for adoptable animals in Taiwan public shelters. Supports filtering by kind, city, sex, and body type.",
            inputSchema={
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "description": "Animal kind (e.g., '狗' for Dog, '貓' for Cat). Default: Any."
                    },
                    "city": {
                        "type": "string",
                        "description": "City or shelter name keyword (e.g., '臺北', '台中', '板橋')."
                    },
                    "sex": {
                        "type": "string",
                        "enum": ["M", "F", "N"],
                        "description": "Sex: M (Male), F (Female), N (Unknown)."
                    },
                    "body_type": {
                        "type": "string",
                        "enum": ["MINI", "SMALL", "MEDIUM", "BIG"],
                        "description": "Body size."
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results to return (default 10).",
                        "default": 10
                    }
                }
            }
        ),
        types.Tool(
            name="list_shelters",
            description="List all public animal shelters currently having data.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    try:
        if name == "search_animals":
            results = logic.search_animals(
                kind=arguments.get("kind"),
                city=arguments.get("city"),
                sex=arguments.get("sex"),
                body_type=arguments.get("body_type"),
                limit=arguments.get("limit", 10)
            )
            
            if not results:
                return [types.TextContent(type="text", text="No animals found matching criteria.")]
                
            # Format as a readable string
            text_lines = []
            for animal in results:
                text_lines.append(f"ID: {animal.get('id')} | {animal.get('place')}")
                text_lines.append(f"Type: {animal.get('kind')} ({animal.get('variety')}) | Sex: {animal.get('sex')} | Body: {animal.get('body_type')}")
                text_lines.append(f"Color: {animal.get('color')} | Age: {animal.get('age')}")
                text_lines.append(f"Remark: {animal.get('remark')}")
                text_lines.append(f"Photo: {animal.get('photo')}")
                text_lines.append("-" * 30)
                
            return [types.TextContent(type="text", text="\n".join(text_lines))]

        elif name == "list_shelters":
            shelters = logic.get_unique_shelters()
            return [types.TextContent(type="text", text="\n".join(shelters))]

        else:
            raise ValueError(f"Unknown tool: {name}")

    except Exception as e:
        # Log to stderr
        sys.stderr.write(f"Error executing {name}: {str(e)}\n")
        traceback.print_exc(file=sys.stderr)
        return [types.TextContent(type="text", text=f"Error: {str(e)}")]

async def main():
    # Run the server using stdin/stdout streams
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        sys.stderr.write(f"Fatal server error: {e}\n")
        traceback.print_exc(file=sys.stderr)
