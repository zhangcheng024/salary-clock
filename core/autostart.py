"""开机自启：复制程序到 %APPDATA%\\牛马时钟\\，并写 HKCU Run 注册表键"""
import os
import shutil
import sys
import winreg

# 固定安装目录，保证注册表里的路径稳定
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "牛马时钟")
RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "牛马时钟"


def _startup_command() -> str:
    """生成写入注册表的启动命令；打包模式下先把 exe 复制到固定目录"""
    if getattr(sys, "frozen", False):
        # 打包后的单文件 exe：复制自身到 %APPDATA%\牛马时钟，路径不再随下载位置变化
        exe_path = os.path.abspath(sys.executable)
        os.makedirs(APP_DIR, exist_ok=True)
        target = os.path.join(APP_DIR, os.path.basename(exe_path))
        if exe_path.lower() != target.lower():
            shutil.copy2(exe_path, target)
        return f'"{target}"'
    # 脚本模式：直接指向当前入口脚本，用 pythonw 后台运行（不弹黑窗）
    entry = os.path.abspath(sys.argv[0])
    pythonw = sys.executable.replace("python.exe", "pythonw.exe")
    if not os.path.exists(pythonw):
        pythonw = sys.executable
    return f'"{pythonw}" "{entry}"'


def enable() -> bool:
    """开启开机自启：复制程序 + 写注册表，失败返回 False"""
    try:
        command = _startup_command()
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH) as key:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command)
        return True
    except OSError as exc:
        print(f"[牛马时钟] 开启开机自启失败: {exc}")
        return False


def disable() -> bool:
    """关闭开机自启：删除注册表键；键本来不存在也视为成功"""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH,
                            0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, VALUE_NAME)
    except FileNotFoundError:
        return True
    except OSError as exc:
        print(f"[牛马时钟] 关闭开机自启失败: {exc}")
        return False
    return True


def is_enabled() -> bool:
    """查询注册表中是否已存在有效的自启键"""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH) as key:
            value, _ = winreg.QueryValueEx(key, VALUE_NAME)
            return bool(value)
    except OSError:
        return False
