from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from shapers_client import ShapersError, post, required_text, result_limit


class FindSimilarProjectsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        data = post(self.runtime.credentials, "/tools/find_similar_projects", {
            "repo": required_text(tool_parameters.get("repo")),
            "limit": result_limit(tool_parameters.get("limit"), 10, 25),
        })
        projects = data.get("projects")
        if not isinstance(projects, list):
            raise ShapersError("Unexpected project response.")
        yield self.create_json_message(data)
        yield self.create_text_message(f"Found {len(projects)} similar project(s).")
