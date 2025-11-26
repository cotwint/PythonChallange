# Python Challenge Project

这是一个使用 Python 和 PyQt5 开发的应用程序。本项目使用 `uv` 进行依赖管理和环境配置。

## 环境配置

本项目使用 [uv](https://github.com/astral-sh/uv) 进行包管理。请确保你已经安装了 `uv`。

### 1. 安装依赖

在项目根目录下运行以下命令来同步依赖环境：

```bash
uv sync
```

这将创建一个虚拟环境并安装所有必要的依赖（包括开发依赖）。

### 2. 激活环境

Windows:
```powershell
.venv\Scripts\activate
```

Linux/macOS:
```bash
source .venv/bin/activate
```

或者，你可以直接使用 `uv run` 来运行命令，而无需显式激活环境。

## 运行应用

使用以下命令启动应用程序：

```bash
uv run python src/examples/ui_main.py
```

## 打包应用

本项目使用 `PyInstaller` 进行打包。

### 构建命令

运行以下命令生成可执行文件：

```bash
uv run pyinstaller --noconfirm --onedir --windowed --clean --name "PythonChallengeApp" --add-data "src/ui/themes;ui/themes" src/examples/ui_main.py
```

*注意：根据你的实际代码结构，可能需要调整 `--add-data` 参数以包含必要的资源文件（如主题、图标等）。*

打包完成后，可执行文件将位于 `dist/PythonChallengeApp/` 目录下。

## 发布

构建生成的 `dist/` 目录和 `build/` 目录已被 `.gitignore` 忽略，**不应**提交到 Git 仓库。

如果你想分享你的应用程序，请将 `dist/PythonChallengeApp` 文件夹压缩，并在 GitHub 仓库的 **Releases** 页面创建一个新版本并上传该压缩包。
