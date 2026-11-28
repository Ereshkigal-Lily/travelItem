import base64
import time

import requests

from graph_chat.log_utils import log

# LangChain 内置的 draw_mermaid_png 写死了 timeout=10 秒，
# 大图渲染容易超时，这里自己请求 mermaid.ink 渲染
TIMEOUT_SECONDS = 30
MAX_RETRIES = 3


def draw_graph(graph, file_name: str):
    """渲染状态图为 PNG。网络失败时降级为保存 Mermaid 源码，可到 https://mermaid.live 手动渲染。"""
    mermaid_syntax = graph.get_graph().draw_mermaid()

    try:
        mermaid_syntax_encoded = base64.b64encode(mermaid_syntax.encode("utf-8")).decode("ascii")
        image_url = f"https://mermaid.ink/img/{mermaid_syntax_encoded}?type=png"
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = requests.get(image_url, timeout=TIMEOUT_SECONDS)
                response.raise_for_status()
                with open(file_name, "wb") as f:
                    f.write(response.content)
                return
            except requests.RequestException as e:
                log.warning(f"渲染图第 {attempt}/{MAX_RETRIES} 次失败: {type(e).__name__}")
                if attempt < MAX_RETRIES:
                    time.sleep(2)
    except Exception as e:
        log.warning(f"图渲染异常: {type(e).__name__}: {e}")

    # 兜底：把 Mermaid 源码存到本地，打开 https://mermaid.live 粘贴即可查看
    mmd_file = file_name.rsplit('.', 1)[0] + '.mmd'
    with open(mmd_file, 'w', encoding='utf-8') as f:
        f.write(mermaid_syntax)
    log.warning(f"在线渲染失败，已保存 Mermaid 源码到 {mmd_file}，可在 https://mermaid.live 打开查看")
