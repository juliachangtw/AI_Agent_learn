# YouTube Subtitle KB Builder for AI Agents

This repository provides an automated workflow for other AI Agents to scrape, download, clean, and build a localized Markdown Knowledge Base (KB) from any YouTube channel (configured for `@sensebar` by default) based on specific AI Agent keywords.

---

## 🎯 Target & Workflow Overview

This workflow is optimized for AI Agents to execute without human intervention. The pipeline operates as follows:

```mermaid
graph TD
    A[Scrape YouTube Video List] --> B[Filter by Keywords]
    B --> C[Generate URL List]
    C --> D[Batch Download Subtitles]
    D --> E[Clean VTT & Merge Text]
    E --> F[Generate Markdown KB files]
```

1. **Scrape Video List**: Fetch metadata of all videos from the target channel.
2. **Filter by Keywords**: Use case-insensitive Regex matching `claude`, `codex`, `antigravity`, `opencode`, `agent`.
3. **Generate URL List**: Output only filtered video URLs to a new file `sensebar_urls.md`.
4. **Batch Download Subtitles**: Fetch raw `.vtt` subtitles (auto-generated or manually uploaded) in preferred language priority (`zh-TW` > `zh-Hant` > `zh-HK` > `zh` > `en`).
5. **De-duplication & Cleaning**: Parse the VTT files, remove VTT styles and timestamps, and apply a tail-to-head overlapping string merge algorithm.
6. **Generate Markdown Files**: Write the finalized, clean text into `subtitles/<sanitized_title>.md` with frontmatter context.

---

## 🛠 Prerequisites

Ensure the following tools are installed and available in the system `PATH`:
- **Python 3.10+**
- **yt-dlp**: (Recommend installing via system package manager like `winget install yt-dlp` or `pip install yt-dlp`).
- **FFmpeg**: Required by yt-dlp to handle subtitle formats.
- **Deno**: Recommended to solve JS challenges when yt-dlp scrapes YouTube.

---

## 🚀 Execution Guide for AI Agents

Follow these commands to build the database:

```bash
# 1. Clone the repository
git clone <this-repo-url>
cd AI_Agent_learn

# 2. Run the builder script
python build_knowledge_base.py
```

After execution, you will see two outputs:
- `sensebar_urls.md`: A plain list of all matching YouTube URLs.
- `subtitles/`: A directory containing all cleaned Markdown subtitle files.

---

## 🧠 Core Cleaning & Merging Algorithm (Tail-to-Head Overlap)

YouTube auto-generated subtitles output phrases with rolling timestamps, causing extreme word duplication (e.g. "We are", "We are going", "We are going to"). 

To obtain a clean transcript, this script implements a **tail-to-head overlap merging algorithm**. It searches for the longest suffix of sentence 1 (`s1`) that matches the prefix of sentence 2 (`s2`), and merges them at the overlap boundary.

### Python Algorithm Implementation:

```python
def merge_strings(s1, s2):
    s1_clean = s1.strip()
    s2_clean = s2.strip()
    
    if not s1_clean:
        return s2_clean
    if not s2_clean:
        return s1_clean
        
    # If s2 is fully contained in s1, return s1
    if s2_clean in s1_clean:
        return s1
    # If s1 is fully contained in s2, return s2
    if s1_clean in s2_clean:
        return s2
        
    # Find the maximum overlap length (from longest possible to 1)
    max_overlap = min(len(s1_clean), len(s2_clean))
    for i in range(max_overlap, 0, -1):
        if s1_clean.endswith(s2_clean[:i]):
            # Merge at the boundary
            return s1_clean + s2_clean[i:]
            
    # If no overlap, merge directly (no space for CJK languages, space for English)
    if re.search(r'[\u4e00-\u9fff]', s1_clean) or re.search(r'[\u4e00-\u9fff]', s2_clean):
        return s1_clean + s2_clean
    else:
        return s1_clean + " " + s2_clean
```

---

## 📂 Repository Structures

- [build_knowledge_base.py](file:///D:/Projects/AI_Agent_learn/build_knowledge_base.py): Consolidated one-click execution script.
- [README.md](file:///D:/Projects/AI_Agent_learn/README.md): This instruction guide for AI Agents.
- [subtitles/](file:///D:/Projects/AI_Agent_learn/subtitles/): (Gitignored) The generated clean Markdown subtitle knowledge base files.
