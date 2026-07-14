import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from config import Config, SUPPORTED_LANGUAGES, IMAGE_EXTENSIONS, PDF_EXTENSION

_HAVE_OCR = True
_HAVE_FITZ = True
try:
    from ocr_engine import OCREngine
except ImportError:
    _HAVE_OCR = False
    OCREngine = None

try:
    from pdf_handler import PDFHandler
except ImportError:
    _HAVE_FITZ = False
    PDFHandler = None


class MiniOCRApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.config = Config()

        self.ocr = OCREngine(lang=self.config.language, use_gpu=self.config.use_gpu) if _HAVE_OCR else None
        self.pdf_handler = PDFHandler() if _HAVE_FITZ else None

        self.file_list: list[tuple[str, str]] = []
        self.results: dict[str, str] = {}
        self._cancel_flag = False
        self._processing = False
        self._queue: queue.Queue = queue.Queue()
        self._tool_buttons: list[ttk.Button] = []

        self._setup_ui()
        self._restore_geometry()
        self._poll_queue()
        self._check_deps()

    def _setup_ui(self):
        self.root.title('MiniOCR - Local OCR Tool')
        self.root.minsize(800, 600)

        style = ttk.Style()
        style.configure('Header.TLabel', font=('Segoe UI', 16, 'bold'))
        style.configure('Count.TLabel', font=('Segoe UI', 9))

        header = ttk.Frame(self.root)
        header.pack(fill=tk.X, padx=12, pady=(10, 4))
        ttk.Label(header, text='MiniOCR', style='Header.TLabel').pack(side=tk.LEFT)
        ttk.Label(header, text='Powered by RapidOCR (PP-OCRv6 + ONNX Runtime)',
                  font=('Segoe UI', 9), foreground='#888').pack(side=tk.LEFT, padx=(8, 0))

        toolbar = ttk.Frame(self.root)
        toolbar.pack(fill=tk.X, padx=12, pady=4)

        self._btn_add_img = ttk.Button(toolbar, text='Add Images', command=self._add_images)
        self._btn_add_img.pack(side=tk.LEFT, padx=(0, 4))
        self._tool_buttons.append(self._btn_add_img)

        self._btn_add_pdf = ttk.Button(toolbar, text='Add PDF', command=self._add_pdfs)
        self._btn_add_pdf.pack(side=tk.LEFT, padx=(0, 4))
        self._tool_buttons.append(self._btn_add_pdf)

        self._btn_add_all = ttk.Button(toolbar, text='Add Files', command=self._add_files)
        self._btn_add_all.pack(side=tk.LEFT, padx=(0, 4))
        self._tool_buttons.append(self._btn_add_all)

        self._btn_remove = ttk.Button(toolbar, text='Remove', command=self._remove_selected)
        self._btn_remove.pack(side=tk.LEFT, padx=(0, 4))
        self._tool_buttons.append(self._btn_remove)

        self._btn_clear = ttk.Button(toolbar, text='Clear List', command=self._clear_files)
        self._btn_clear.pack(side=tk.LEFT)
        self._tool_buttons.append(self._btn_clear)

        self._file_count_var = tk.StringVar(value='0 files')
        ttk.Label(toolbar, textvariable=self._file_count_var,
                  style='Count.TLabel').pack(side=tk.RIGHT)

        list_frame = ttk.LabelFrame(self.root, text='File List', padding=4)
        list_frame.pack(fill=tk.BOTH, expand=False, padx=12, pady=4)

        inner = ttk.Frame(list_frame)
        inner.pack(fill=tk.BOTH, expand=True)
        self._file_listbox = tk.Listbox(inner, selectmode=tk.EXTENDED,
                                        font=('Segoe UI', 10))
        scroll_y = ttk.Scrollbar(inner, orient=tk.VERTICAL, command=self._file_listbox.yview)
        self._file_listbox.configure(yscrollcommand=scroll_y.set)
        self._file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        list_frame.configure(height=150)

        settings = ttk.Frame(self.root)
        settings.pack(fill=tk.X, padx=12, pady=6)

        ttk.Label(settings, text='Language:').pack(side=tk.LEFT)
        self._lang_var = tk.StringVar(value=self.config.language)
        lang_cb = ttk.Combobox(settings, textvariable=self._lang_var, width=12, state='readonly')
        lang_cb['values'] = sorted(SUPPORTED_LANGUAGES.keys())
        lang_cb.pack(side=tk.LEFT, padx=(4, 12))

        self._gpu_var = tk.BooleanVar(value=self.config.use_gpu)
        ttk.Checkbutton(settings, text='Use GPU', variable=self._gpu_var).pack(side=tk.LEFT, padx=(0, 12))

        self._start_btn = ttk.Button(settings, text='\u25b6 Start OCR', command=self._start_ocr)
        self._start_btn.pack(side=tk.LEFT, padx=(0, 4))
        self._cancel_btn = ttk.Button(settings, text='\u2715 Cancel', command=self._cancel_ocr, state=tk.DISABLED)
        self._cancel_btn.pack(side=tk.LEFT)

        progress_frame = ttk.Frame(self.root)
        progress_frame.pack(fill=tk.X, padx=12, pady=(0, 4))
        self._progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate')
        self._progress_bar.pack(fill=tk.X, expand=True)

        self._progress_label = ttk.Label(progress_frame, text='', font=('Segoe UI', 9))
        self._progress_label.pack()

        result_frame = ttk.LabelFrame(self.root, text='Results', padding=4)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        inner_r = ttk.Frame(result_frame)
        inner_r.pack(fill=tk.BOTH, expand=True)
        self._result_text = tk.Text(inner_r, wrap=tk.WORD, font=('Segoe UI', 10),
                                    state=tk.DISABLED)
        scroll_r = ttk.Scrollbar(inner_r, orient=tk.VERTICAL, command=self._result_text.yview)
        self._result_text.configure(yscrollcommand=scroll_r.set)
        self._result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_r.pack(side=tk.RIGHT, fill=tk.Y)

        bottom = ttk.Frame(self.root)
        bottom.pack(fill=tk.X, padx=12, pady=(4, 10))
        self._btn_save = ttk.Button(bottom, text='Save Results', command=self._save_results)
        self._btn_save.pack(side=tk.LEFT, padx=(0, 4))
        self._tool_buttons.append(self._btn_save)

        self._btn_copy = ttk.Button(bottom, text='Copy All', command=self._copy_results)
        self._btn_copy.pack(side=tk.LEFT, padx=(0, 4))
        self._tool_buttons.append(self._btn_copy)

        self._btn_clear_res = ttk.Button(bottom, text='Clear Results', command=self._clear_results)
        self._btn_clear_res.pack(side=tk.LEFT)
        self._tool_buttons.append(self._btn_clear_res)

        self._status_var = tk.StringVar(value='Ready')
        ttk.Label(bottom, textvariable=self._status_var,
                  font=('Segoe UI', 9), foreground='#555').pack(side=tk.RIGHT)

        self._update_listbox()

    def _check_deps(self):
        missing = []
        if not _HAVE_OCR:
            missing.append('rapidocr / onnxruntime')
        if not _HAVE_FITZ:
            missing.append('PyMuPDF')
        if missing:
            msg = 'Missing dependencies: ' + ', '.join(missing)
            self._status_var.set(msg)
            self._start_btn.configure(state=tk.DISABLED)

    def _restore_geometry(self):
        try:
            geo = self.config.window_geometry
            if 'x' in geo and '+' in geo:
                self.root.geometry(geo)
            else:
                self.root.geometry('960x720')
        except Exception:
            self.root.geometry('960x720')

    def _save_geometry(self):
        try:
            self.config.window_geometry = self.root.geometry()
            self.config.save()
        except Exception:
            pass

    def _add_images(self):
        files = filedialog.askopenfilenames(
            title='Select image files',
            initialdir=self.config.last_dir or None,
            filetypes=[('Image files', '*.png *.jpg *.jpeg *.bmp *.tiff *.tif *.webp'),
                       ('All files', '*.*')],
        )
        if not files:
            return
        self.config.last_dir = str(Path(files[0]).parent)
        added = 0
        for f in files:
            if Path(f).suffix.lower() in IMAGE_EXTENSIONS:
                if not any(f == item[0] for item in self.file_list):
                    self.file_list.append((f, Path(f).name))
                    added += 1
        if added:
            self._update_listbox()

    def _add_pdfs(self):
        files = filedialog.askopenfilenames(
            title='Select PDF files',
            initialdir=self.config.last_dir or None,
            filetypes=[('PDF files', '*.pdf'), ('All files', '*.*')],
        )
        if not files:
            return
        self.config.last_dir = str(Path(files[0]).parent)
        added = 0
        for f in files:
            if Path(f).suffix.lower() == PDF_EXTENSION:
                if not any(f == item[0] for item in self.file_list):
                    self.file_list.append((f, Path(f).name))
                    added += 1
        if added:
            self._update_listbox()

    def _add_files(self):
        files = filedialog.askopenfilenames(
            title='Select files',
            initialdir=self.config.last_dir or None,
            filetypes=[('Supported files', '*.png *.jpg *.jpeg *.bmp *.tiff *.tif *.webp *.pdf'),
                       ('All files', '*.*')],
        )
        if not files:
            return
        self.config.last_dir = str(Path(files[0]).parent)
        added = 0
        for f in files:
            ext = Path(f).suffix.lower()
            if ext in IMAGE_EXTENSIONS or ext == PDF_EXTENSION:
                if not any(f == item[0] for item in self.file_list):
                    self.file_list.append((f, Path(f).name))
                    added += 1
        if added:
            self._update_listbox()

    def _remove_selected(self):
        sel = self._file_listbox.curselection()
        if not sel:
            return
        for index in reversed(sel):
            del self.file_list[index]
        self._update_listbox()

    def _clear_files(self):
        self.file_list.clear()
        self._update_listbox()

    def _update_listbox(self):
        self._file_listbox.delete(0, tk.END)
        for fpath, display in self.file_list:
            self._file_listbox.insert(tk.END, display)
        self._file_count_var.set(f'{len(self.file_list)} files')

    def _start_ocr(self):
        if not self.file_list:
            messagebox.showinfo('Info', 'Please add files first')
            return
        if self._processing or not self.ocr:
            return

        self._processing = True
        self._cancel_flag = False
        self.results.clear()
        self._set_ui_busy(True)

        self.ocr.set_language(self._lang_var.get())
        self.ocr.set_gpu(self._gpu_var.get())
        self._progress_bar.start(15)

        t = threading.Thread(target=self._process_all, daemon=True)
        t.start()

    def _cancel_ocr(self):
        self._cancel_flag = True
        self._queue.put(('status', 'Canceling...'))

    def _process_all(self):
        total = len(self.file_list)
        self._queue.put(('clear_results',))

        for idx, (fpath, display) in enumerate(self.file_list, 1):
            if self._cancel_flag:
                break

            ext = Path(fpath).suffix.lower()
            self._queue.put(('status', f'Processing ({idx}/{total}): {display}'))

            try:
                if ext in IMAGE_EXTENSIONS:
                    text = self.ocr.recognize(fpath)
                    if not text.strip():
                        text = '(no text detected)'
                    self._queue.put(('result', fpath, display, text))
                elif ext == PDF_EXTENSION:
                    if self.pdf_handler is None:
                        self._queue.put(('result', fpath, display, '[Error] PyMuPDF not installed'))
                        continue

                    self._queue.put(('status', f'Parsing PDF: {display}'))
                    pages = self.pdf_handler.convert_to_images(fpath, dpi=self.config.dpi)
                    if self._cancel_flag:
                        break

                    combined = []
                    for pidx, page_img in enumerate(pages, 1):
                        if self._cancel_flag:
                            break
                        self._queue.put(('status', f'Recognizing: {display} (page {pidx}/{len(pages)})'))
                        text = self.ocr.recognize_from_image(page_img)
                        if text.strip():
                            combined.append(f'(Page {pidx})\n{text}')

                    if self._cancel_flag:
                        break
                    full_text = '\n\n'.join(combined) if combined else '(no text detected)'
                    self._queue.put(('result', fpath, display, full_text))
            except Exception as e:
                self._queue.put(('result', fpath, display, f'[Error] {e}'))

        self._queue.put(('done',))

    def _poll_queue(self):
        while not self._queue.empty():
            msg = self._queue.get()
            cmd = msg[0]

            if cmd == 'result':
                _, fpath, display, text = msg
                self.results[fpath] = text
                self._append_result(display, text)
            elif cmd == 'status':
                self._status_var.set(msg[1])
            elif cmd == 'clear_results':
                self._clear_results()
            elif cmd == 'done':
                self._processing = False
                self._set_ui_busy(False)
                self._progress_bar.stop()
                if self._cancel_flag:
                    self._status_var.set('Canceled')
                else:
                    self._status_var.set(f'Done - {len(self.results)} files recognized')
                self._cancel_flag = False

        self.root.after(100, self._poll_queue)

    def _append_result(self, display: str, text: str):
        self._result_text.configure(state=tk.NORMAL)
        sep = f"{'='*40}\nFile: {display}\n{'='*40}\n"
        self._result_text.insert(tk.END, sep)
        self._result_text.insert(tk.END, text + '\n\n')
        self._result_text.see(tk.END)
        self._result_text.configure(state=tk.DISABLED)

    def _set_ui_busy(self, busy: bool):
        state = tk.DISABLED if busy else tk.NORMAL
        for btn in self._tool_buttons:
            btn.configure(state=state)
        self._start_btn.configure(state=tk.DISABLED if busy else tk.NORMAL)
        self._cancel_btn.configure(state=tk.NORMAL if busy else tk.DISABLED)
        if not busy:
            self._progress_bar.stop()

    def _save_results(self):
        if not self.results:
            messagebox.showinfo('Info', 'No results to save')
            return
        path = filedialog.asksaveasfilename(
            defaultextension='.txt',
            filetypes=[('Text files', '*.txt'), ('All files', '*.*')],
            title='Save recognition results',
        )
        if not path:
            return
        try:
            lines = []
            for fpath, text in self.results.items():
                display = Path(fpath).name
                lines.append(f"{'='*40}")
                lines.append(f"File: {display}")
                lines.append(f"{'='*40}")
                lines.append(text)
                lines.append('')
            Path(path).write_text('\n'.join(lines), encoding='utf-8')
            self._status_var.set(f'Saved to: {path}')
        except Exception as e:
            messagebox.showerror('Save failed', str(e))

    def _copy_results(self):
        if not self.results:
            messagebox.showinfo('Info', 'No results to copy')
            return
        lines = []
        for fpath, text in self.results.items():
            display = Path(fpath).name
            lines.append(f"{'='*40}")
            lines.append(f"File: {display}")
            lines.append(f"{'='*40}")
            lines.append(text)
            lines.append('')
        text = '\n'.join(lines)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._status_var.set('Copied to clipboard')

    def _clear_results(self):
        self._result_text.configure(state=tk.NORMAL)
        self._result_text.delete('1.0', tk.END)
        self._result_text.configure(state=tk.DISABLED)
        self.results.clear()


def main():
    root = tk.Tk()
    app = MiniOCRApp(root)
    root.protocol('WM_DELETE_WINDOW', lambda: (app._save_geometry(), root.destroy()))
    root.mainloop()


if __name__ == '__main__':
    main()
