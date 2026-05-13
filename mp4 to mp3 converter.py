"""
Multi Conversion App
-----------------------------------
Features:
- Convert Local MP4 → MP3
- Download YouTube → MP4 (360p / 720p / Highest)
- Download & Convert YouTube → MP3 (lowest)
Output Folder: D:\Wardrobe\mp4mp3
"""

import os
import threading
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from moviepy.editor import VideoFileClip
from pytubefix import YouTube


OUTPUT_DIR = r"D:\Wardrobe\mp4mp3"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------- Helper Functions ----------
def convert_file(input_path, output_folder, on_update=None):
    """Convert a single MP4 file to MP3."""
    try:
        basename = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(output_folder, f"{basename}.mp3")

        if on_update:
            on_update(f"Converting: {basename} → MP3")

        with VideoFileClip(input_path) as video:
            audio = video.audio
            if not audio:
                raise RuntimeError("No audio track found.")
            audio.write_audiofile(output_path, logger=None)
            audio.close()

        if on_update:
            on_update(f"Saved: {output_path}")
        return True, output_path
    except Exception as e:
        traceback.print_exc()
        if on_update:
            on_update(f"Error: {e}")
        return False, str(e)


# ---------- YOUTUBE DOWNLOAD SECTION ----------
def download_youtube_video(url, output_path, quality="360p", audio_only=False, on_update=None):
    """Download YouTube video or MP3 safely using pytubefix."""
    try:
        if on_update:
            on_update("Processing YouTube link...")

        # Clean link (remove ?si= etc.)
        if "?" in url:
            url = url.split("?")[0]
        url = url.strip()

        yt = YouTube(url)
        if audio_only:
            stream = yt.streams.filter(only_audio=True).first()
        else:
            if quality == "720p":
                stream = yt.streams.filter(progressive=True, res="720p").first()
            elif quality == "360p":
                stream = yt.streams.filter(progressive=True, res="360p").first()
            else:
                stream = yt.streams.get_highest_resolution()

        if not stream:
            raise Exception(f"No {quality} stream available for this video.")

        if on_update:
            on_update(f"Downloading: {yt.title} ({quality})")

        stream.download(output_path)

        if audio_only:
            # Convert downloaded file to MP3
            video_path = stream.default_filename
            full_video_path = os.path.join(output_path, video_path)
            convert_file(full_video_path, output_path, on_update)

        if on_update:
            on_update(f"Downloaded: {yt.title}")

        return True, yt.title

    except Exception as e:
        traceback.print_exc()
        if on_update:
            on_update(f"Download failed: {e}")
        return False, str(e)


# ---------- GUI ----------
class App:
    def __init__(self, root):
        self.root = root
        root.title("MP4 & YouTube Converter")
        root.geometry("900x600")
        root.configure(bg="#101820")
        root.resizable(True, True)
        root.attributes("-alpha", 0.97)

        self.status_var = tk.StringVar(value="Ready — Output: " + OUTPUT_DIR)
        self.files = []
        self.quality = tk.StringVar(value="360p")

        self.build_ui()

    def build_ui(self):
        title = tk.Label(
            self.root,
            text="🎧 MP4 & YouTube Converter",
            font=("Segoe UI Semibold", 22),
            bg="#101820",
            fg="#00bfff",
        )
        title.pack(pady=10)

        subtitle = tk.Label(
            self.root,
            text="Local MP4 → MP3   |   YouTube → MP4   |   YouTube → MP3",
            font=("Segoe UI", 10),
            bg="#101820",
            fg="#a0a0a0",
        )
        subtitle.pack()

        # Frame Container
        frame = ttk.Frame(self.root)
        frame.pack(padx=20, pady=20, fill=tk.BOTH, expand=True)

        style = ttk.Style()
        style.configure("TFrame", background="#101820")
        style.configure("TButton", background="#00bfff", foreground="black", font=("Segoe UI", 10))
        style.configure("TLabel", background="#101820", foreground="white")

        # Local MP4 → MP3
        local_frame = ttk.LabelFrame(frame, text="1️⃣ Local MP4 → MP3", padding=10)
        local_frame.pack(fill=tk.X, pady=10)

        self.files_listbox = tk.Listbox(local_frame, width=80, height=6, bg="#0f1a24", fg="white")
        self.files_listbox.pack(pady=5)

        ttk.Button(local_frame, text="Add MP4 Files", command=self.add_files).pack(side=tk.LEFT, padx=5)
        ttk.Button(local_frame, text="Remove Selected", command=self.remove_selected).pack(side=tk.LEFT)
        ttk.Button(local_frame, text="Convert → MP3", command=self.convert_local).pack(side=tk.RIGHT, padx=5)

        # YouTube Download
        yt_frame = ttk.LabelFrame(frame, text="2️⃣ YouTube Download", padding=10)
        yt_frame.pack(fill=tk.X, pady=10)

        self.url_entry = ttk.Entry(yt_frame, width=70)
        self.url_entry.pack(pady=5)

        q_frame = ttk.Frame(yt_frame)
        q_frame.pack()
        for q in ["360p", "720p", "Highest"]:
            ttk.Radiobutton(q_frame, text=q, variable=self.quality, value=q).pack(side=tk.LEFT, padx=8)

        ttk.Button(yt_frame, text="Download Video", command=self.download_video).pack(pady=5)

        # YouTube to MP3
        yt_mp3_frame = ttk.LabelFrame(frame, text="3️⃣ YouTube → MP3 (lowest quality)", padding=10)
        yt_mp3_frame.pack(fill=tk.X, pady=10)

        self.url_entry_mp3 = ttk.Entry(yt_mp3_frame, width=70)
        self.url_entry_mp3.pack(pady=5)

        ttk.Button(yt_mp3_frame, text="Download & Convert → MP3", command=self.download_and_convert).pack(pady=5)

        # Status Bar
        status_label = tk.Label(
            self.root,
            textvariable=self.status_var,
            anchor="w",
            bg="#0c141c",
            fg="#00bfff",
            font=("Segoe UI", 9),
        )
        status_label.pack(fill=tk.X, side=tk.BOTTOM, ipady=6)

    # ---------- Local MP4 → MP3 ----------
    def add_files(self):
        paths = filedialog.askopenfilenames(title="Select MP4 files", filetypes=[("MP4 files", "*.mp4;*.mov;*.m4v")])
        for p in paths:
            if p not in self.files:
                self.files.append(p)
                self.files_listbox.insert(tk.END, p)

    def remove_selected(self):
        sel = list(self.files_listbox.curselection())
        for i in reversed(sel):
            self.files_listbox.delete(i)
            del self.files[i]

    def convert_local(self):
        if not self.files:
            messagebox.showwarning("No files", "Please select MP4 files first.")
            return
        self.status_var.set("Starting conversion...")
        threading.Thread(target=self._convert_local_thread, daemon=True).start()

    def _convert_local_thread(self):
        for f in self.files:
            convert_file(f, OUTPUT_DIR, self.status_var.set)
        self.status_var.set("All conversions complete.")

    # ---------- YouTube Download ----------
    def download_video(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please enter a YouTube link.")
            return
        quality = self.quality.get()
        self.status_var.set(f"Starting YouTube download ({quality})...")
        threading.Thread(target=self._yt_download_thread, args=(url, quality), daemon=True).start()

    def _yt_download_thread(self, url, quality):
        ok, msg = download_youtube_video(url, OUTPUT_DIR, quality, audio_only=False, on_update=self.status_var.set)
        if ok:
            self.status_var.set(f"✅ {msg}")
        else:
            messagebox.showerror("Error", msg)
            self.status_var.set("❌ Download failed.")

    # ---------- YouTube → MP3 ----------
    def download_and_convert(self):
        url = self.url_entry_mp3.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please enter a YouTube link.")
            return
        self.status_var.set("Starting YouTube → MP3 conversion...")
        threading.Thread(target=self._yt_to_mp3_thread, args=(url,), daemon=True).start()

    def _yt_to_mp3_thread(self, url):
        ok, msg = download_youtube_video(url, OUTPUT_DIR, "360p", audio_only=True, on_update=self.status_var.set)
        if ok:
            self.status_var.set(f"✅ {msg} converted to MP3")
        else:
            messagebox.showerror("Error", msg)
            self.status_var.set("❌ Conversion failed.")


# ---------- Run App ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()