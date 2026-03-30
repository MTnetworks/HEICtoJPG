import argparse
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from PIL import Image
import pillow_heif


def find_heic_files(input_path: Path, recursive: bool):
    if input_path.is_file():
        if input_path.suffix.lower() in {".heic", ".heif"}:
            return [input_path]
        return []
    pattern = "**/*" if recursive else "*"
    return [
        p
        for p in input_path.glob(pattern)
        if p.is_file() and p.suffix.lower() in {".heic", ".heif"}
    ]


def convert_heic_to_jpg(
    src: Path,
    dst_dir: Path,
    quality: int = 95,
    overwrite: bool = False,
):
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / (src.stem + ".jpg")
    if dst.exists() and not overwrite:
        return False, f"目标已存在，跳过: {dst}"
    try:
        image = Image.open(src)
        image = image.convert("RGB")
        image.save(dst, format="JPEG", quality=quality)
        return True, f"转换成功: {src} -> {dst}"
    except Exception as exc:
        return False, f"转换失败: {src}，原因: {exc}"


def run_conversion(
    input_path_str: str,
    output_dir_str: str | None,
    recursive: bool,
    quality: int,
    overwrite: bool,
    log,
):
    input_path = Path(input_path_str).expanduser().resolve()
    if not input_path.exists():
        log(f"输入路径不存在: {input_path}")
        return
    output_dir = (
        Path(output_dir_str).expanduser().resolve()
        if output_dir_str
        else (input_path.parent if input_path.is_file() else input_path)
    )
    heic_files = find_heic_files(input_path, recursive)
    if not heic_files:
        log("未找到任何 HEIC/HEIF 文件")
        return
    success_count = 0
    fail_count = 0
    for src in heic_files:
        ok, message = convert_heic_to_jpg(
            src,
            output_dir,
            quality=quality,
            overwrite=overwrite,
        )
        log(message)
        if ok:
            success_count += 1
        else:
            fail_count += 1
    log(f"完成：成功 {success_count} 个，失败 {fail_count} 个")


def parse_args():
    parser = argparse.ArgumentParser(
        description="HEIC/HEIF 转 JPG 的命令行工具",
    )
    parser.add_argument(
        "input",
        type=str,
        help="输入路径，可以是单个 HEIC 文件或包含 HEIC 文件的文件夹",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=str,
        default=None,
        help="输出 JPG 文件夹；默认与输入文件/文件夹相同",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="当输入为文件夹时，递归查找子文件夹中的 HEIC 文件",
    )
    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        default=95,
        help="JPG 质量（1-100，默认 95）",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="如目标 JPG 已存在，是否覆盖",
    )
    return parser.parse_args()


def main_cli():
    pillow_heif.register_heif_opener()
    args = parse_args()

    def log(message: str):
        print(message)

    run_conversion(
        args.input,
        args.output_dir,
        args.recursive,
        args.quality,
        args.overwrite,
        log,
    )


def main_gui():
    pillow_heif.register_heif_opener()
    root = tk.Tk()
    root.title("HEIC 转 JPG")
    input_var = tk.StringVar()
    output_var = tk.StringVar()
    recursive_var = tk.BooleanVar(value=True)
    overwrite_var = tk.BooleanVar(value=False)
    quality_var = tk.IntVar(value=95)
    frame = tk.Frame(root, padx=10, pady=10)
    frame.pack(fill=tk.BOTH, expand=True)
    tk.Label(frame, text="输入文件/文件夹:").grid(row=0, column=0, sticky="w")
    input_entry = tk.Entry(frame, textvariable=input_var, width=40)
    input_entry.grid(row=0, column=1, sticky="we")

    def choose_file():
        path = filedialog.askopenfilename(
            filetypes=[("HEIC 文件", "*.heic *.heif"), ("所有文件", "*.*")]
        )
        if path:
            input_var.set(path)

    def choose_dir():
        path = filedialog.askdirectory()
        if path:
            input_var.set(path)

    tk.Button(frame, text="选文件", command=choose_file).grid(row=0, column=2, padx=5)
    tk.Button(frame, text="选文件夹", command=choose_dir).grid(row=0, column=3)
    tk.Label(frame, text="输出文件夹:").grid(row=1, column=0, sticky="w", pady=(8, 0))
    output_entry = tk.Entry(frame, textvariable=output_var, width=40)
    output_entry.grid(row=1, column=1, sticky="we", pady=(8, 0))

    def choose_output_dir():
        path = filedialog.askdirectory()
        if path:
            output_var.set(path)

    tk.Button(frame, text="浏览", command=choose_output_dir).grid(
        row=1, column=2, padx=5, pady=(8, 0)
    )
    tk.Checkbutton(frame, text="递归子文件夹", variable=recursive_var).grid(
        row=2, column=0, sticky="w", pady=(8, 0)
    )
    tk.Checkbutton(frame, text="覆盖已存在 JPG", variable=overwrite_var).grid(
        row=2, column=1, sticky="w", pady=(8, 0)
    )
    tk.Label(frame, text="JPG 质量:").grid(row=3, column=0, sticky="w", pady=(8, 0))
    quality_scale = tk.Scale(
        frame,
        from_=50,
        to=100,
        orient=tk.HORIZONTAL,
        variable=quality_var,
    )
    quality_scale.grid(row=3, column=1, columnspan=3, sticky="we", pady=(8, 0))
    log_text = tk.Text(frame, height=8)
    log_text.grid(row=4, column=0, columnspan=4, sticky="nsew", pady=(8, 0))
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(4, weight=1)

    def gui_log(message: str):
        log_text.configure(state="normal")
        log_text.insert(tk.END, message + "\n")
        log_text.see(tk.END)
        log_text.configure(state="disabled")
        root.update_idletasks()

    def start_convert():
        input_path_str = input_var.get().strip()
        if not input_path_str:
            messagebox.showerror("错误", "请选择输入文件或文件夹")
            return
        output_dir_str = output_var.get().strip() or None
        log_text.configure(state="normal")
        log_text.delete("1.0", tk.END)
        log_text.configure(state="disabled")
        try:
            run_conversion(
                input_path_str,
                output_dir_str,
                recursive_var.get(),
                quality_var.get(),
                overwrite_var.get(),
                gui_log,
            )
            messagebox.showinfo("完成", "转换完成")
        except Exception as exc:
            messagebox.showerror("错误", str(exc))

    tk.Button(frame, text="开始转换", command=start_convert).grid(
        row=5, column=0, columnspan=4, pady=(8, 0)
    )
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main_gui()
    else:
        main_cli()

