// 键是 GitHub 的「所有者/仓库名」。缺少译文时，网页会显示作者原文。
const translations = {
  "upscayl/upscayl": "在电脑上用 AI 放大图片，支持 Windows、macOS 和 Linux。",
  "danielgatis/rembg": "去掉图片背景，可以用命令行操作，也能在 Python 里调用。",
  "nadermx/backgroundremover": "在命令行里用 AI 去掉图片或视频的背景。",
  "imgly/background-removal-js": "直接在浏览器里去掉图片背景。",
  "CookSleep/gpt_image_playground": "用 GPT Image、Gemini 等模型生成和编辑图片，支持画板标注和局部修改。",
  "yossdotpro/removerized": "一套在浏览器里运行的 AI 图片工具，离线也能用。",
  "scraed/LanPaint": "在 ComfyUI 等工具里修补图片，或用柔边蒙版局部编辑图片和视频。",

  "openai/whisper": "用大量粗略标注的语音训练，能把说话的内容转成文字。",
  "ggml-org/whisper.cpp": "用 C 和 C++ 运行 OpenAI 的 Whisper 语音识别模型。",
  "cjpais/Handy": "完全离线的语音转文字应用，可以扩展功能。",
  "Zackriya-Solutions/meetily": "在电脑上把会议语音转成文字，并区分不同的发言人。",
  "SYSTRAN/faster-whisper": "用 CTranslate2 加速 Whisper 的语音转写。",
  "m-bain/whisperX": "把语音转成文字，标出每个词的时间，还能区分说话人。",

  "heygen-com/hyperframes": "用 AI 剪辑视频素材，也可以把写好的 HTML 渲染成 MP4 视频。",
  "nexu-io/openmotion": "把参考视频转成可编辑的动态图形，套用自己的品牌素材后导出 MP4。",
  "krillinai/OpenCreator": "用 AI 下载、翻译、配音和剪辑视频，也能制作图片和音频。",
  "mutonby/openshorts": "用 AI 从长视频里选出精彩片段，剪成带字幕和配音的竖屏短片。",
  "Anil-matcha/AI-Youtube-Shorts-Generator": "用大模型找出 YouTube 长视频的精彩片段，自动转写并裁成竖屏短片。",
  "modelscope/FunClip": "在本机转写视频、生成字幕，再用大模型辅助剪出需要的片段。",

  "AppFlowy-IO/AppFlowy": "团队可以在同一个 AI 工作区管理项目、维护知识库，自己掌管数据。",
  "siyuan-note/siyuan": "自己搭建知识库，和 AI 助手一起整理资料。",
  "lfnovo/open-notebook": "用开源方式实现 NotebookLM 这类 AI 笔记工具。",
  "AgriciDaniel/claude-obsidian": "让 Claude 在 Obsidian 里阅读、关联和归档资料，整理成互相链接的 Markdown 笔记。",
  "codexu/note-gen": "先随手记录，再让 AI 把零散内容整理成 Markdown 笔记。",
  "inkeep/openknowledge": "和 AI 一起编辑 Markdown 笔记，把相关页面连成知识库。",
  "tianma-if/edgeever": "支持网页剪藏和多端同步的 AI 笔记应用，能插入表格、白板和思维导图。",

  "ollama/ollama": "在自己的电脑上运行 DeepSeek、Qwen、Gemma 等 AI 模型。",
  "ggml-org/llama.cpp": "用 C 和 C++ 在本机运行大语言模型。",
  "unslothai/unsloth": "在本机运行和训练大语言模型与扩散模型。",
  "mudler/LocalAI": "在自己的设备上运行语言、视觉和语音等模型，没有独立显卡也能用。",
  "qualcomm/GenieX": "用几行代码，在高通骁龙设备上本地运行语言模型和能看图的模型。",
  "leejet/stable-diffusion.cpp": "用 C 和 C++ 在显卡上运行扩散模型，支持 SD、FLUX 和 Qwen-Image 等。",
  "SciSharp/LLamaSharp": "在 C# 和 .NET 应用里调用本机的大语言模型。",

  "anomalyco/opencode": "一个开源的 AI 编程助手，能帮你写代码。",
  "openai/codex": "在终端里运行的 AI 编程助手。",
  "earendil-works/pi": "一套 AI 助手开发工具，提供统一的模型接口、终端界面和命令行编程助手。",
  "cline/cline": "能自主执行编程任务，可作为编辑器扩展、命令行助手或开发包使用。",
  "can1357/oh-my-pi": "把集成开发环境的功能接进 AI 编程助手。",
  "QwenLM/qwen-code": "在终端、代码编辑器、桌面、浏览器或聊天窗口里使用 AI 编程助手。"
};

// 沿用项目自己的大小写。没有别名时直接显示仓库名。
const names = {
  "upscayl/upscayl": "Upscayl",
  "danielgatis/rembg": "Rembg",
  "nadermx/backgroundremover": "Background Remover",
  "CookSleep/gpt_image_playground": "GPT Image Playground",
  "openai/whisper": "Whisper",
  "heygen-com/hyperframes": "HyperFrames",
  "inkeep/openknowledge": "OpenKnowledge",
  "ollama/ollama": "Ollama",
  "anomalyco/opencode": "OpenCode",
  "openai/codex": "Codex",
  "cline/cline": "Cline",
  "QwenLM/qwen-code": "Qwen Code"
};
