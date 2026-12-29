from collections.abc import Mapping
from typing import Any

from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from dify_plugin.interfaces.tool import ToolProvider

from shapers_client import ShapersError, post


class ShapersProvider(ToolProvider):
    def _validate_credentials(self, credentials: Mapping[str, Any]) -> None:
        # Check access without spending a profile lookup or exposing a person's data.
        try:
            catalog = post(credentials, "/mcp", {
                "jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {},
            }, timeout=15)
        except ShapersError as exc:
            raise ToolProviderCredentialValidationError(str(exc)) from None
        result = catalog.get("result")
        if (
            catalog.get("jsonrpc") != "2.0"
            or catalog.get("id") != 1
            or not isinstance(result, dict)
            or not isinstance(result.get("tools"), list)
            or not result["tools"]
        ):
            raise ToolProviderCredentialValidationError("Unable to verify the Shapers tool catalog.")
