# TQC 執行器核心：同一份程式碼同時用在
#   1) 本機題庫驗證（verify_bank.py）
#   2) 瀏覽器內的 Pyodide Worker（src/runner/runner.py 為本檔複本）
# 請保持兩邊一致。
import builtins
import io
import os
import sys
import traceback


def run_user_code(code, stdin_text="", io_mode="separate", files_before=None, files_after=None, workdir=None):
    """執行學生程式，回傳 dict：stdout / stderr / files / error_type。

    io_mode:
      separate    -> input() 的提示字照常寫入 stdout，但輸入值不回顯（一般考試輸出）
      interactive -> 模擬終端機：提示字 + 輸入值 + 換行 都寫入輸出紀錄
    """
    files_before = files_before or {}
    files_after = files_after or []
    out = io.StringIO()
    err = io.StringIO()
    stdin_stream = io.StringIO(stdin_text if stdin_text.endswith("\n") or stdin_text == "" else stdin_text + "\n")

    def fake_input(prompt=""):
        out.write(str(prompt))
        line = stdin_stream.readline()
        if line == "":
            raise EOFError("EOF when reading a line（輸入資料已經讀完，程式卻還在呼叫 input()）")
        line = line.rstrip("\n").rstrip("\r")
        if io_mode == "interactive":
            out.write(line + "\n")
        return line

    old_cwd = os.getcwd()
    old_input = builtins.input
    old_stdout, old_stderr, old_stdin = sys.stdout, sys.stderr, sys.stdin
    error_type = None
    result_files = {}
    try:
        if workdir:
            os.makedirs(workdir, exist_ok=True)
            os.chdir(workdir)
            for name in os.listdir("."):
                if os.path.isfile(name):
                    os.remove(name)
        for name, content in files_before.items():
            with open(name, "w", encoding="utf-8") as f:
                f.write(content)
        builtins.input = fake_input
        sys.stdout, sys.stderr, sys.stdin = out, err, stdin_stream
        try:
            compiled = compile(code, "<學生程式>", "exec")
            exec(compiled, {"__name__": "__main__", "__builtins__": builtins})
        except SystemExit:
            pass
        except SyntaxError:
            error_type = "SyntaxError"
            err.write(traceback.format_exc(limit=0))
        except BaseException as e:  # noqa: BLE001
            error_type = type(e).__name__
            tb = traceback.extract_tb(e.__traceback__)
            user_frames = [fr for fr in tb if fr.filename == "<學生程式>"]
            err.write("Traceback（只顯示你的程式）:\n")
            for fr in user_frames:
                err.write(f"  第 {fr.lineno} 行\n")
            err.write(f"{type(e).__name__}: {e}\n")
        for name in files_after:
            try:
                with open(name, "r", encoding="utf-8") as f:
                    result_files[name] = f.read()
            except FileNotFoundError:
                result_files[name] = None
    finally:
        builtins.input = old_input
        sys.stdout, sys.stderr, sys.stdin = old_stdout, old_stderr, old_stdin
        os.chdir(old_cwd)
    return {"stdout": out.getvalue(), "stderr": err.getvalue(), "files": result_files, "error_type": error_type}


def normalize(text, mode="normalized"):
    if text is None:
        return None
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if mode == "strict":
        return text
    if mode == "tokens":
        return " ".join(text.split())
    lines = [ln.rstrip() for ln in text.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def outputs_match(actual, expected, mode="normalized"):
    return normalize(actual, mode) == normalize(expected, mode)
