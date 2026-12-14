"""Shared Google GenAI routing for validation, scripts and images.

Select an API explicitly: key prefixes do not identify API restrictions or IAM.
Vertex requests with a project use a project resource path. Without a project,
use the projectless global API-key endpoint, omitting project and location.
"""
import logging
import os
from typing import Optional, Tuple

from google import genai

logger = logging.getLogger("koma_banana.client_factory")


def is_enterprise_key(key: str) -> bool:
    """Legacy hint only; never override an explicitly selected platform."""
    return key.strip().startswith(("AQ.", "AQ_"))


def create_genai_client(
    api_key: Optional[str] = None,
    platform: Optional[str] = None,
    project: Optional[str] = None,
    location: Optional[str] = None,
) -> Tuple[genai.Client, str]:
    effective_key = (
        api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    ).strip()
    if not effective_key:
        raise ValueError("No API Key provided.")
    if platform not in (None, "gemini_api", "vertex_ai"):
        raise ValueError("Unsupported platform; choose gemini_api or vertex_ai.")
    use_vertex = platform == "vertex_ai" or (
        platform is None and is_enterprise_key(effective_key)
    )
    if use_vertex:
        proj = (project or os.getenv("GOOGLE_CLOUD_PROJECT") or "").strip()
        kwargs = {}
        if proj:
            kwargs = {
                "project": proj,
                "location": (
                    location or os.getenv("GOOGLE_CLOUD_LOCATION") or "global"
                ).strip(),
            }
        # Passing location alone produces projects/None/locations/global.
        client = genai.Client(vertexai=True, api_key=effective_key, **kwargs)
        return client, "enterprise"
    # Prevent GOOGLE_GENAI_USE_* environment variables from changing the API.
    return genai.Client(vertexai=False, api_key=effective_key), "developer"


def _validation_error(error: Exception, api_key: str) -> str:
    detail = str(error)
    if api_key:
        detail = detail.replace(api_key, "[REDACTED]")
    lowered = detail.lower()
    if "not allowed by policy" in lowered:
        hint = (
            "请求被策略拒绝。若直接调用成功而网页失败，检查服务进程继承的 "
            "HTTP_PROXY / HTTPS_PROXY 及代理访问策略；也需核对 key 的 API 限制。"
            "该错误不能直接判定为 API 未启用或 SA 权限不足。"
        )
    elif "api_key_service_blocked" in lowered:
        hint = "检查此 key 的 API 限制是否允许当前服务及方法。"
    elif any(s in lowered for s in ("service_disabled", "has not been used", "is disabled")):
        hint = "检查错误中指定的项目是否启用了对应 API。"
    elif any(s in lowered for s in ("api_key_invalid", "unauthenticated", "401")):
        hint = "检查 key 是否有效；GCP 接口需要可用于该接口的绑定 SA 的授权密钥。"
    elif any(s in lowered for s in ("permission_denied", "403", "permission")):
        hint = "检查 key 的 API/IP 限制、SA 绑定及 SA 在目标项目上的 IAM 权限。"
    elif any(s in lowered for s in ("resource_exhausted", "429", "quota")):
        hint = "请求被配额或限流拒绝，请检查配额和结算状态。"
    elif any(s in lowered for s in ("not_found", "404")):
        hint = "检查目标项目、模型和区域；模型不存在不等于 key 无效。"
    elif any(s in lowered for s in ("timeout", "timed out", "connect", "ssl")):
        hint = "检查本机到 Google API 的网络、代理和 TLS 连接。"
    else:
        hint = "请根据原始错误检查配置；连接测试失败不一定表示 key 无效。"
    return f"{hint}\n{detail[:1200]}"


def probe_and_validate_key(
    api_key: str,
    platform: Optional[str] = None,
    project: Optional[str] = None,
    location: Optional[str] = None,
) -> Tuple[bool, str, str]:
    """Test countTokens on the selected API without switching API or listing models.

    Listing models is not an equivalent authentication test. Token counting
    does not validate image generation permissions, capability or quota.
    """
    clean_key = api_key.strip()
    client = None
    selected = platform or ("vertex_ai" if is_enterprise_key(clean_key) else "gemini_api")
    service = (
        "aiplatform.googleapis.com" if selected == "vertex_ai"
        else "generativelanguage.googleapis.com"
    )
    try:
        client, _ = create_genai_client(clean_key, selected, project, location)
        client.models.count_tokens(
            model="gemini-2.5-flash", contents="hello",
            config={"http_options": {"timeout": 15000, "retry_options": {"attempts": 1}}},
        )
        return (
            True, selected,
            f"{service} 的 countTokens 请求成功；图像模型权限与配额需在生成时验证。",
        )
    except Exception as error:
        logger.info("Connection test failed for %s (%s)", selected, type(error).__name__)
        return False, selected, f"连接测试未通过（{service}）：\n{_validation_error(error, clean_key)}"
    finally:
        if client is not None:
            client.close()
