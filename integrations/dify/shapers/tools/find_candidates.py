from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from shapers_client import ShapersError, post, required_text, result_limit


class FindCandidatesTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        brief = required_text(tool_parameters.get("job_description"))
        if "/" not in brief and len(brief.encode()) < 15:
            raise ValueError("Describe the work in more detail or enter a GitHub repository.")
        data = post(self.runtime.credentials, "/tools/find_candidates", {
            "input": brief,
            "limit": result_limit(tool_parameters.get("limit"), 20, 20),
        }, timeout=120)
        candidates = data.get("candidates")
        if not isinstance(candidates, list):
            raise ShapersError("Unexpected candidate response.")
        yield self.create_json_message(data)
        yield self.create_text_message(f"Found {len(candidates)} candidate(s).")
