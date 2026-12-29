from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from shapers_client import ShapersError, post, required_text


class GetProfileTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        handle = required_text(tool_parameters.get("handle")).removeprefix("@")
        data = post(self.runtime.credentials, "/tools/get_profile", {"handle": required_text(handle)})
        name = (
            data.get("display_name") or data.get("name")
            or data.get("login_name") or data.get("person_id")
        )
        if not name and data.get("view") != "profile":
            raise ShapersError("Unexpected profile response.")
        yield self.create_json_message(data)
        yield self.create_text_message(f"Profile for {name or handle}.")
