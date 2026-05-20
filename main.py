import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Windows terminal encoding workaround
if sys.platform == "win32" and sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def print_banner():
    banner = """
+===========================================+
|         Video Summary Agent               |
|   输入视频链接 -> 提取内容 -> LLM 总结 -> Markdown  |
|                                            |
|   支持: Bilibili / 抖音                     |
|   输入 /exit 退出                          |
+===========================================+
"""
    print(banner)


def print_step(label: str):
    print(f"[*] {label}...", end=" ", flush=True)


def print_done():
    print("OK")


def process_url(url: str) -> bool:
    from agent.graph import run_agent

    url = url.strip()
    if not url:
        return True

    print_step("解析链接")
    result = run_agent(url)

    error = result.get("error")
    if error:
        print(f"\n[ERROR] {error}")
        return True

    output = result.get("output_path", "")
    if output:
        print(f"\n[SAVED] {output}")

        # 打印预览
        try:
            with open(output, "r", encoding="utf-8") as f:
                content = f.read()
            preview = content[:500]
            print(f"\n{'=' * 40}")
            print(preview)
            if len(content) > 500:
                print("...")
            print(f"{'=' * 40}")
        except Exception:
            pass
    else:
        print("\n[WARN] No output file generated")

    return True


def main():
    print_banner()

    while True:
        try:
            line = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not line:
            continue

        if line.lower() in ("/exit", "/quit"):
            print("Bye")
            break

        if line.lower() == "/clear":
            os.system("cls" if os.name == "nt" else "clear")
            print_banner()
            continue

        process_url(line)


if __name__ == "__main__":
    main()
