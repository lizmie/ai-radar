"""匿名或用 Actions 的临时令牌查询 GitHub。全部校验通过后才写入文件。"""

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BEIJING = timezone(timedelta(hours=8))
PER_CATEGORY = 6
CANDIDATE_TARGET = 12  # 含上榜的 6 个，备选不占用其他分类的展示名额
PAGE_SIZE = 100
MIN_STARS = 150
MAX_AGE = timedelta(days=180)
QUERIES = {
    "image": ["topic:image-upscaling", "topic:background-removal", "topic:image-editing"],
    "speech": ["topic:speech-to-text", '"speech recognition" in:description'],
    "video": ["topic:video-editing", "topic:video-editor"],
    "notes": ["topic:note-taking", "topic:knowledge-management"],
    "local": ["topic:llama", "topic:ggml", "topic:local-llm", "topic:local-ai"],
    "code": ['"coding agent" in:description', "topic:coding-agent"],
}

# 主题只提供线索。简介还必须明确说明对应功能。
FUNCTIONS = {
    "image": r"image (?:(?:&|and) video )?upscal|ai image (?:toolkit|editor|generation & editing)|"
             r"(?:^|tool to )remove (?:images? )?backgrounds?|background remov(?:er|ing tool)|"
             r"ai .{0,10}(?:image|photo) (?:enhanc|edit)|inpainting .{0,40}comfyui|"
             r"(?:gpt image|ai).{0,35}(?:图片生成与编辑|图像编辑|图片编辑|抠图)|ai 图片工作台",
    "speech": r"speech[- ]to[- ]text (?:app|tool|with|library|engine)|speech recognition|"
              r"whisper (?:model|transcription)|(?:whisper|parakeet) transcription|"
              r"(?:voice|speech)[- ]to[- ]text dictation|transcription (?:app|tool)|^(?:离线|本地)?(?:语音识别|语音转文字)",
    "video": r"\bai[- ]video edit|\bai[- ]clip generator|(?:ai|llm)[- ]assisted clipp|"
             r"llm highlight detection|\bai\b.{0,35}(?:video clipper|video editing)|"
             r"editable motion graphics.{0,240}agent|video translation.{0,60}edits with agents|"
             r"(?:ai|大模型).{0,12}(?:视频剪辑|智能剪辑|自动剪辑)",
    "notes": r"notebook ?lm|(?:\bai\b|llm|claude|智能体).{0,90}(?:note|knowledge|wiki|obsidian|笔记|知识库)|"
             r"(?:note|knowledge|wiki|obsidian|笔记|知识库).{0,90}(?:\bai\b|llm|claude|智能体)",
    "local": r"\brun(?:ning)? .{0,60}\b(?:llms?|models?)\b.{0,60}(?:\blocal(?:ly)?\b|offline|hardware|"
             r"on (?:your |a |any )?(?:own )?(?:pc|mac|computer|laptop|device|cpu|gpu)\b)|"
             r"(?:llm|diffusion model) inference (?:in (?:pure )?c|with (?:a )?single)|"
             r"get up and running with .{0,140}models|local (?:llm|ai) (?:runtime|engine|inference)|"
             r"本地运行.{0,10}(?:大模型|llm)",
    "code": r"^\W*(?:(?:the|an?|autonomous|ai|free|open[- ]source|local[- ]first|terminal|"
            r"open|fast|intelligent|agentic|cli|multi[- ]model|desktop) +)*coding agent(?:[., ]|$)|"
            r"coding agent (?:harness|desktop)\b|agent toolkit.{0,80}coding agent cli\b|"
            r"ai coding agent for (?:terminal|ide|desktop|vs code)|^(?:开源)?ai 编程助手",
}
# 知识管理主题还包含智能体记忆、技能包、阅读器等。只有明确面向笔记整理的才入选。
NOTE_PURPOSE = re.compile(
    r"note[- ]taking|notebook ?lm|ai notebooks?|generate notes|obsidian notes|"
    r"personal (?:wiki|knowledge base)|llm wiki|视频知识库|整理笔记", re.I
)
EXCLUDE = re.compile(
    r"\b(?:awesome|tutorials?|roadmap|cheat[- ]?sheets?|curated|courses?|benchmarks?|"
    r"papers?|handbook|textbook|workshops?|model zoo|prompt library|prompt gallery|boilerplate|awesome-list|"
    r"unmaintained|archived|deprecated|abandoned|discontinued|nsfw)\b|"
    r"skill that teaches |(?:list|collection|directory) of |(?:^|/|[- ])(?:resources|examples|cheatsheet|guide|list)(?:$|[- ])|"
    r"教程|清单|合集|资料汇总|资源列表|论文集|停止(?:更新|维护)|不再维护|已归档", re.I
)
REPO = re.compile(r"[a-zA-Z0-9-]+/(?!\.{1,2}$)[a-zA-Z0-9_.-]+")


RETIRED = re.compile(
    r"no longer (?:(?:being|actively) )?(?:maintained|developed|supported)|"
    r"(?:project|repo(?:sitory)?|software) (?:is|has been|was) (?:now )?(?:archived|deprecated|discontinued|unmaintained)|"
    r"(?:本项目|此项目|该项目|仓库).{0,20}(?:停止维护|不再维护|停止更新|已归档)", re.I
)
USAGE = re.compile(
    r"\b(?:installation|install|download|quick[- ]?start|getting started|usage|set[- ]?up|"
    r"docker (?:run|compose)|npm|npx|pip|interactive demo|build from source)\b|安装|快速开始|使用方法|下载", re.I
)


def request(path, parse, *, readme=False, raw=False):
    headers = {"User-Agent": "ai-radar", "Accept": "application/vnd.github+json"}
    if readme:
        headers["Accept"] = "application/vnd.github.raw+json"
    if not raw and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    host = "https://raw.githubusercontent.com/" if raw else "https://api.github.com/"
    req = Request(host + path, headers=headers)
    for attempt in range(3):
        delay = 3 * (attempt + 1)
        try:
            with urlopen(req, timeout=40) as response:
                return parse(response)
        except HTTPError as exc:
            if readme and exc.code == 404:
                return ""  # 无使用文档的候选不收录
            if exc.code not in (403, 429, 500, 502, 503, 504) or attempt == 2:
                raise
            if exc.code in (403, 429):
                delay = min(90, max(5, int(exc.headers.get("Retry-After", 65))))
        except (URLError, TimeoutError, ValueError):
            if attempt == 2:
                raise
        print(f"请求异常，{delay} 秒后重试", flush=True)
        time.sleep(delay)


def parse_page(response):
    result = json.load(response)
    items = result["items"]
    if (result["incomplete_results"] is not False or not isinstance(items, list)
            or len(items) != min(PAGE_SIZE, result["total_count"]) or len(items) < PER_CATEGORY
            or len({item["id"] for item in items}) != len(items)):
        raise ValueError("搜索结果不完整或数量异常")
    return items


def search(term, cutoff):
    params = urlencode({
        "q": f"{term} stars:>={MIN_STARS} pushed:>={cutoff.date()} archived:false fork:false is:public",
        "sort": "stars", "order": "desc", "per_page": PAGE_SIZE,
    })
    items = request("search/repositories?" + params, parse_page)
    print(f"{term}  获取 {len(items)} 个候选", flush=True)
    return items


def documented(repo):
    # 只读文档文本，不访问里面的链接，也不运行示例。
    def read(response):
        return response.read(1024 * 1024).decode("utf-8", "replace")

    name = repo["full_name"]
    # 本机匿名检查至少 72 份文档，先直接读取默认分支的公开文件，避免耗尽 API 配额。
    text = ""
    if os.getenv("GITHUB_ACTIONS") != "true":
        text = request(f"{name}/HEAD/README.md", read, readme=True, raw=True)
    if not text:
        text = request(f"repos/{name}/readme", read, readme=True)
    return bool(USAGE.search(text) and not RETIRED.search(text))


def eligible(repo, category, cutoff):
    name = repo["full_name"]
    desc = (repo["description"] or "").strip()
    topics = " ".join(repo.get("topics") or [])
    if (repo["archived"] or repo["disabled"] or repo["fork"] or repo["private"]
            or repo.get("is_template") or repo.get("mirror_url") or not repo["language"]
            or not repo["size"] or not desc or not REPO.fullmatch(name)
            or not repo["pushed_at"] or repo["stargazers_count"] < MIN_STARS
            or datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00")) < cutoff):
        return False
    if RETIRED.search(desc) or EXCLUDE.search(f"{name} {desc} {topics}".replace("_", " ")):
        return False
    if category == "notes" and ("persistent memory for" in desc.casefold() or (
            "note-taking" not in (repo.get("topics") or []) and not NOTE_PURPOSE.search(desc))):
        return False
    if repo["language"] in ("Jupyter Notebook", "Markdown"):
        return False
    return bool(re.search(FUNCTIONS[category], desc, re.I | re.S))


def validate(snapshot):
    tools = snapshot["tools"]
    if (len(tools) != PER_CATEGORY * len(QUERIES)
            or any(sum(t["category"] == c for t in tools) != PER_CATEGORY for c in QUERIES)
            or len({t["id"] for t in tools}) != len(tools)
            or len({t["repo"].split("/")[-1].casefold() for t in tools}) != len(tools)
            or not {t["id"] for t in tools} <= set(snapshot["seen"])):
        raise ValueError("分类数量不对、仓库重复或历史编号不完整")
    for t in tools:
        if (not REPO.fullmatch(t["repo"]) or not t["description"].strip()
                or type(t["stars"]) is not int or t["stars"] < 0 or type(t["id"]) is not int):
            raise ValueError("工具信息不完整")


def candidate_pools(cutoff, query, check):
    """先按类别取够上榜工具，再沿用同一套规则复核备选。"""
    used = set()
    used_names = set()
    pools = {key: [] for key in QUERIES}
    remaining = {}
    stats = {}

    def fill(key, target):
        for repo in remaining[key]:
            rid = repo["id"]
            name = repo["full_name"].split("/")[1].casefold()
            if rid in used or name in used_names or not check(repo):
                continue
            pools[key].append(repo)
            used.add(rid)
            used_names.add(name)
            if len(pools[key]) == target:
                break

    for key, terms in QUERIES.items():
        matches = {}
        for term in terms:
            for repo in query(term, cutoff):
                if eligible(repo, key, cutoff):
                    matches[repo["id"]] = repo
        stats[key] = {"matched": len(matches)}
        remaining[key] = iter(sorted(matches.values(), key=lambda r: (-r["stargazers_count"], r["id"])))
        fill(key, PER_CATEGORY)
        if len(pools[key]) < PER_CATEGORY:
            raise ValueError(f"{key} 通过筛选、去重和文档复核的工具不足 {PER_CATEGORY} 个")

    for key, pool in pools.items():
        fill(key, CANDIDATE_TARGET)
        stats[key]["verified"] = len(pool)
        print(f"{key}  初筛 {stats[key]['matched']} 个，已核实 {len(pool)} 个，展示 {PER_CATEGORY} 个", flush=True)
        if len(pool) < CANDIDATE_TARGET:
            print(f"提醒：{key} 的合格候选少于 {CANDIDATE_TARGET} 个，请检查搜索范围。")
    return pools, stats


def collect(previous, now, query=search, check=documented):
    pools, stats = candidate_pools(now - MAX_AGE, query, check)
    old = {t["id"]: t["stars"] for t in previous["tools"]}
    seen = set(previous["seen"])
    tools = []
    for category, pool in pools.items():
        for repo in pool[:PER_CATEGORY]:
            rid = repo["id"]
            stars = repo["stargazers_count"]
            license_info = repo["license"]
            license_id = license_info.get("spdx_id") if license_info else None
            if license_info and license_id in (None, "NOASSERTION", "NONE"):
                license_id = "未识别许可证"
            pushed = datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
            tools.append({
                "id": rid, "repo": repo["full_name"], "category": category,
                "description": repo["description"], "stars": stars,
                "delta": stars - old[rid] if rid in old else None, "new": rid not in seen,
                "updated": pushed.astimezone(BEIJING).date().isoformat(), "license": license_id,
            })
    # 只记录实际展示过的工具。备选以后第一次上榜时仍然标「新」。
    snapshot = {"updatedAt": now.isoformat(timespec="seconds"), "candidateStats": stats,
                "tools": tools, "seen": sorted(seen | {t["id"] for t in tools})}
    validate(snapshot)
    return snapshot


def web_data(snapshot):
    # 只写 JSON 对象字面量，转义 HTML 特殊字符与 JS 换行符，不拼接仓库文本。
    public = {k: snapshot[k] for k in ("updatedAt", "tools")}
    encoded = json.dumps(public, ensure_ascii=False, indent=2, allow_nan=False)
    for char in "<>&\u2028\u2029":
        encoded = encoded.replace(char, f"\\u{ord(char):04x}")
    return "const radarData = " + encoded + ";\n"


def update(root=ROOT, query=search, check=documented):
    archive = root / "archive"
    output = root / "site" / "data.js"
    last = max(archive.glob("*.json"), default=None)
    previous = {"tools": [], "seen": []}
    if last:
        previous = json.loads(last.read_text(encoding="utf-8"))
        validate(previous)
    elif output.exists():
        raise ValueError("找不到已有网页的历史存档，请检查 archive 目录")
    now = datetime.now(BEIJING).replace(microsecond=0)
    if last and now <= datetime.fromisoformat(previous["updatedAt"]):
        raise ValueError("本次时间未晚于上次存档")
    snapshot = collect(previous, now, query, check)
    snapshot["updatedAt"] = datetime.now(BEIJING).isoformat(timespec="seconds")
    stamp = datetime.fromisoformat(snapshot["updatedAt"]).strftime("%Y-%m-%d_%H%M%S")
    target = archive / f"{stamp}.json"
    raw = json.dumps(snapshot, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    script = web_data(snapshot)
    archive.mkdir(exist_ok=True)
    # 两个文件先在同一磁盘写完，避免中断时留下半份 JSON 或半个网页。
    with TemporaryDirectory(dir=root) as staging:
        data = Path(staging) / "data.js"
        backup = Path(staging) / target.name
        data.write_text(script, encoding="utf-8")
        backup.write_text(raw, encoding="utf-8")
        if target.exists():
            raise FileExistsError("本秒已有存档，请稍后再试")
        backup.rename(target)
        try:
            data.replace(output)
        except OSError:
            target.unlink()
            raise
    print(f"已存档 {target.name}，共 {len(snapshot['tools'])} 个工具")


if __name__ == "__main__":
    try:
        update()
    except Exception as error:
        sys.exit(f"更新失败：{error}")
