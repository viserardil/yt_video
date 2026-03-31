import yt_dlp
import os
import sys
import glob


def find_tool(tool_name):
    """Windows'ta winget ile kurulmuş araçları bulur."""
    winget_dir = os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "Microsoft", "WinGet", "Packages"
    )
    
    # Winget paketlerinde ara
    if os.path.exists(winget_dir):
        pattern = os.path.join(winget_dir, "**", f"{tool_name}.exe")
        results = glob.glob(pattern, recursive=True)
        if results:
            return results[0]
    
    # Deno için özel kontrol
    if tool_name == "deno":
        deno_path = os.path.join(os.environ.get("USERPROFILE", ""), ".deno", "bin", "deno.exe")
        if os.path.exists(deno_path):
            return deno_path
    
    return None


def setup_environment():
    """ffmpeg ve deno yollarını PATH'e ekler."""
    tools = ["ffmpeg", "ffprobe", "deno"]
    dirs_to_add = set()
    
    for tool in tools:
        path = find_tool(tool)
        if path:
            tool_dir = os.path.dirname(path)
            dirs_to_add.add(tool_dir)
            print(f"  ✅ {tool} bulundu: {tool_dir}")
        else:
            print(f"  ⚠️  {tool} bulunamadı")
    
    # PATH'e ekle
    current_path = os.environ.get("PATH", "")
    for d in dirs_to_add:
        if d not in current_path:
            os.environ["PATH"] = d + os.pathsep + current_path
            current_path = os.environ["PATH"]


def get_video_info(url):
    """Video bilgilerini çeker ve ekrana yazdırır."""
    with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
        info = ydl.extract_info(url, download=False)
        print(f"\n{'='*60}")
        print(f"📹 Başlık   : {info.get('title', 'Bilinmiyor')}")
        print(f"👤 Kanal    : {info.get('uploader', 'Bilinmiyor')}")
        print(f"⏱️  Süre     : {info.get('duration_string', 'Bilinmiyor')}")
        print(f"👁️  Görüntülenme: {info.get('view_count', 'Bilinmiyor'):,}")
        print(f"{'='*60}\n")
        return info


def download_video(url, output_path="downloads", quality="best"):
    """
    YouTube videosunu indirir.
    
    Args:
        url: YouTube video URL'si
        output_path: İndirme klasörü
        quality: Video kalitesi ('best', '1080', '720', '480', 'audio')
    """
    os.makedirs(output_path, exist_ok=True)

    # Kalite ayarları
    format_options = {
        "best": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "1080": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]",
        "720": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]",
        "480": "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480]",
        "audio": "bestaudio[ext=m4a]/bestaudio",
    }

    selected_format = format_options.get(quality, format_options["best"])

    ydl_opts = {
        "format": selected_format,
        "outtmpl": os.path.join(output_path, "%(title)s.%(ext)s"),
        "merge_output_format": "mp4" if quality != "audio" else None,
        "progress_hooks": [progress_hook],
        "postprocessors": [],
    }

    # Sadece ses indiriyorsak mp3'e çevir
    if quality == "audio":
        ydl_opts["postprocessors"].append({
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        })
        ydl_opts.pop("merge_output_format")

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        print(f"\n⬇️  İndirme başlıyor... (Kalite: {quality})")
        ydl.download([url])
        print(f"\n✅ İndirme tamamlandı! Klasör: {os.path.abspath(output_path)}")


def progress_hook(d):
    """İndirme ilerleme durumunu gösterir."""
    if d["status"] == "downloading":
        percent = d.get("_percent_str", "N/A")
        speed = d.get("_speed_str", "N/A")
        eta = d.get("_eta_str", "N/A")
        sys.stdout.write(f"\r📥 İndiriliyor: {percent} | Hız: {speed} | Kalan: {eta}   ")
        sys.stdout.flush()
    elif d["status"] == "finished":
        print(f"\n📦 İndirme bitti, işleniyor...")


def download_playlist(url, output_path="downloads", quality="best"):
    """YouTube playlist'ini indirir."""
    os.makedirs(output_path, exist_ok=True)

    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": os.path.join(output_path, "%(playlist_title)s/%(playlist_index)s - %(title)s.%(ext)s"),
        "merge_output_format": "mp4",
        "progress_hooks": [progress_hook],
        "ignoreerrors": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        print(f"\n📋 Playlist indirme başlıyor...")
        ydl.download([url])
        print(f"\n✅ Playlist indirme tamamlandı!")


def main():
    print("=" * 60)
    print("       🎬 YouTube Video İndirici (yt-dlp)")
    print("=" * 60)
    
    print("\n🔍 Araçlar kontrol ediliyor...")
    setup_environment()

    url = input("\n🔗 YouTube URL'sini girin: ").strip()

    if not url:
        print("❌ URL boş olamaz!")
        return

    # Video bilgilerini göster
    try:
        info = get_video_info(url)
    except Exception as e:
        print(f"❌ Video bilgisi alınamadı: {e}")
        return

    # Kalite seçimi
    print("Kalite seçenekleri:")
    print("  1) En iyi kalite (best)")
    print("  2) 1080p")
    print("  3) 720p")
    print("  4) 480p")
    print("  5) Sadece ses (MP3)")

    choice = input("\nSeçiminiz (1-5, varsayılan 1): ").strip() or "1"

    quality_map = {"1": "best", "2": "1080", "3": "720", "4": "480", "5": "audio"}
    quality = quality_map.get(choice, "best")

    # İndir
    try:
        if "playlist" in url.lower() or info.get("_type") == "playlist":
            download_playlist(url, quality=quality)
        else:
            download_video(url, quality=quality)
    except Exception as e:
        print(f"\n❌ İndirme hatası: {e}")


if __name__ == "__main__":
    main()
