import os
import re
import shutil
import subprocess
import winreg

def get_latest_path():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"System\CurrentControlSet\Control\Session Manager\Environment") as key:
            machine = winreg.QueryValueEx(key, "Path")[0]
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment") as key:
            user = winreg.QueryValueEx(key, "Path")[0]
        return f"{machine};{user}"
    except Exception as e:
        return os.environ.get("PATH", "")

# 確保 yt-dlp 可被調用
os.environ["PATH"] = get_latest_path()

# 設定
channel_url = "https://www.youtube.com/@sensebar/videos"
raw_dir = "raw_subtitles"
output_dir = "subtitles"
keywords = [
    r"claude", 
    r"codex", 
    r"antigravity", 
    r"opencode", 
    r"open\s*code",
    r"ai\s*agent", 
    r"agent"
]

os.makedirs(raw_dir, exist_ok=True)
os.makedirs(output_dir, exist_ok=True)

pattern = re.compile("|".join(keywords), re.IGNORECASE)

def sanitize_filename(name):
    sanitized = re.sub(r'[\\/*?:"<>|]', "_", name)
    sanitized = re.sub(r'_+', "_", sanitized).strip("_ ")
    return sanitized

def clean_vtt_line(line):
    line = re.sub(r'<[^>]+>', '', line)
    line = re.sub(r'align:\S+', '', line)
    line = re.sub(r'position:\S+', '', line)
    line = re.sub(r'size:\S+', '', line)
    return line.strip()

def merge_strings(s1, s2):
    s1_clean = s1.strip()
    s2_clean = s2.strip()
    
    if not s1_clean:
        return s2_clean
    if not s2_clean:
        return s1_clean
        
    if s2_clean in s1_clean:
        return s1
    if s1_clean in s2_clean:
        return s2
        
    max_overlap = min(len(s1_clean), len(s2_clean))
    for i in range(max_overlap, 0, -1):
        if s1_clean.endswith(s2_clean[:i]):
            return s1_clean + s2_clean[i:]
            
    if re.search(r'[\u4e00-\u9fff]', s1_clean) or re.search(r'[\u4e00-\u9fff]', s2_clean):
        return s1_clean + s2_clean
    else:
        return s1_clean + " " + s2_clean

def parse_vtt_to_clean_text(vtt_path):
    if not os.path.exists(vtt_path):
        return "無法讀取字幕檔。"
        
    with open(vtt_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
        
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
            continue
        if "-->" in line:
            continue
        if line.isdigit():
            continue
            
        line = clean_vtt_line(line)
        if line:
            cleaned_lines.append(line)
            
    if not cleaned_lines:
        return "字幕檔內容為空。"
        
    merged_lines = []
    current_sentence = ""
    
    for line in cleaned_lines:
        current_sentence = merge_strings(current_sentence, line)
        if len(current_sentence) > 60 or any(char in current_sentence[-3:] for char in ["。", "？", "！", "?", "!"]):
            merged_lines.append(current_sentence)
            current_sentence = ""
            
    if current_sentence:
        merged_lines.append(current_sentence)
        
    paragraphs = []
    temp_para = []
    char_count = 0
    for sentence in merged_lines:
        temp_para.append(sentence)
        char_count += len(sentence)
        if char_count > 250 or sentence.endswith(("。", "？", "！")):
            paragraphs.append("".join(temp_para))
            temp_para = []
            char_count = 0
            
    if temp_para:
        paragraphs.append("".join(temp_para))
        
    return "\n\n".join(paragraphs)

def main():
    print("Step 1: 取得頻道影片清單...")
    cmd_list = [
        "yt-dlp", 
        "--flat-playlist", 
        "--print", "%(title)s ||| %(id)s", 
        channel_url
    ]
    
    result = subprocess.run(cmd_list, capture_output=True, shell=True)
    if result.returncode != 0:
        # 嘗試解碼
        try:
            err = result.stderr.decode("cp950", errors="replace")
        except:
            err = result.stderr.decode("utf-8", errors="replace")
        print(f"取得頻道清單失敗: {err}")
        return
        
    try:
        stdout_str = result.stdout.decode("cp950", errors="replace")
    except:
        stdout_str = result.stdout.decode("utf-8", errors="replace")
        
    lines = stdout_str.strip().split("\n")
    print(f"共取得 {len(lines)} 部影片，開始依關鍵字篩選...")
    
    matched_videos = []
    for line in lines:
        if not line.strip():
            continue
        parts = line.split(" ||| ")
        if len(parts) < 2:
            continue
        title, video_id = parts[0].strip(), parts[1].strip()
        
        if pattern.search(title):
            matched_videos.append({"title": title, "id": video_id})
            
    print(f"篩選完成！共 {len(matched_videos)} 部符合關鍵字的影片。")
    
    # 產生網址清單
    with open("sensebar_urls.md", "w", encoding="utf-8") as f_urls:
        f_urls.write("\n".join([f"https://www.youtube.com/watch?v={v['id']}" for v in matched_videos]))
    print("已更新 sensebar_urls.md。")
    
    # 批次下載字幕並轉換
    for idx, v in enumerate(matched_videos, 1):
        video_id = v["id"]
        title = v["title"]
        url = f"https://www.youtube.com/watch?v={video_id}"
        sanitized_title = sanitize_filename(title)
        
        print(f"[{idx}/{len(matched_videos)}] 處理中: {title} ({video_id})...")
        
        # 下載字幕
        cmd_sub = [
            "yt-dlp",
            "--write-subs",
            "--write-auto-subs",
            "--skip-download",
            "--sub-lang", "zh-Hant,zh-TW,zh-HK,zh,en",
            "-o", f"{raw_dir}/{video_id}.%(ext)s",
            url
        ]
        subprocess.run(cmd_sub, capture_output=True, shell=True)
        
        # 尋找下載的 vtt
        sub_file = None
        langs_priority = [".zh-TW.vtt", ".zh-Hant.vtt", ".zh-HK.vtt", ".zh.vtt", ".en.vtt"]
        
        if os.path.exists(raw_dir):
            id_files = [f for f in os.listdir(raw_dir) if f.startswith(video_id) and f.endswith(".vtt")]
            if id_files:
                for lang in langs_priority:
                    matched = [f for f in id_files if f.endswith(lang)]
                    if matched:
                        sub_file = os.path.join(raw_dir, matched[0])
                        break
                if not sub_file:
                    sub_file = os.path.join(raw_dir, id_files[0])
                    
        # 轉換
        if sub_file:
            clean_text = parse_vtt_to_clean_text(sub_file)
            md_content = f"# [影片字幕] {title}\n\n- 影片連結：[{url}]({url})\n- 影片 ID：`{video_id}`\n\n---\n\n{clean_text}\n"
        else:
            md_content = f"# [影片字幕] {title}\n\n- 影片連結：[{url}]({url})\n- 影片 ID：`{video_id}`\n\n---\n\n> [!WARNING]\n> 此影片未提供字幕檔，亦無法取得自動產生的字幕。\n"
            
        with open(os.path.join(output_dir, f"{sanitized_title}.md"), "w", encoding="utf-8") as f_out:
            f_out.write(md_content)
            
    # 清理
    if os.path.exists(raw_dir):
        shutil.rmtree(raw_dir)
    print("任務完成！字幕 Markdown 知識庫已成功建構。")

if __name__ == "__main__":
    main()
