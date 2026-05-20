from langgraph.graph import StateGraph, START, END
from agent.state import VideoAgentState
from agent.nodes import parse_url_node, extract_node, summarize_node, save_md_node


def build_graph() -> StateGraph:
    builder = StateGraph(VideoAgentState)

    # 注册节点
    builder.add_node("parse_url", parse_url_node)
    builder.add_node("extract", extract_node)
    builder.add_node("summarize", summarize_node)
    builder.add_node("save_md", save_md_node)

    # 边
    builder.add_edge(START, "parse_url")
    builder.add_edge("parse_url", "extract")
    builder.add_edge("extract", "summarize")
    builder.add_edge("summarize", "save_md")
    builder.add_edge("save_md", END)

    return builder.compile()


# 快捷运行函数
def run_agent(url: str) -> VideoAgentState:
    graph = build_graph()
    result = graph.invoke({
        "url": url,
        "platform": "",
        "video_title": "",
        "transcript": "",
        "transcript_path": "",
        "summary": "",
        "output_path": "",
        "error": None,
    })
    return result
