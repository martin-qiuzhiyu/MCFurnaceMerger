# MC 熔炉合成器

> 剪辑，如此简单~

一个 Windows 桌面端音视频合成与轻量剪辑工具：把视频与 MP3/WAV 音频合成带混合音轨的 MP4，也可以直接在时间线上切分、拖动、裁剪音频，自动生成并烧录白字黑边的居中字幕。界面采用 Minecraft 熔炉风格。

![软件界面](README_assets/editor_ui.png)

## 主要功能

- **熔炉式合成界面**：左侧放入视频与音频，中间是流动灰白进度箭头，右侧是成品预览。
- **双轨时间线**：视频轨 / 音频轨，显示音频波形；可拖动播放头定位、拖动片段调整位置。
- **轻量剪辑**：片段右键菜单支持「在此处切分 / 删除 / 复制 / 从此刻播放」；片段两端可拖动裁剪，直接改变长度与起始源位置。
- **撤销 / 重做**、吸附到播放头与整秒、选中高亮、Delete 删除、S 切分、双击轨道播放。
- **双路音量**：视频原声与新增音频各自独立调节 0%–200%，调低哪一路，成片中对应部分就变小。
- **独立字幕台**：字幕识别完全独立于合成流程。音源可选「视频原声 / 新增音频 / 成品视频」，**只放一个视频也能识别字幕**，无需另加音频。
  - **一键识别全片**：整段音源一次识别，替换当前字幕轨。
  - **手动区间识别**：把播放头移到起点点「开始识别」，再移到终点点「停止识别」，只识别该时间段并**追加**到字幕轨；时间轴位置会正确偏移。
  - 放宽了 VAD 静音阈值与语音前后补齐，长停顿、轻声不再被截断导致检测过短。
  - 样式为微软雅黑粗体、纯白字、黑色描边、底部居中，随分辨率自适应，无底色方框；也可导入 SRT。
  - **双击字幕直接编辑**：识别结果难免有误，左侧字幕条双击即可行内修改文字，时间自动保留，字幕轨与烧录内容同步更新。
- **版本命名**：成品默认命名为 `原视频名（熔炼版【1】）.mp4`，每次合成自动递增并跳过已存在文件，原视频始终保留。源视频在 C 盘时，默认成品改存到 `D:\MCFurnaceMerger\成品`，避免写入 C 盘。
- **播放互斥不残声**：视频预览与「从此刻播放音频」严格互斥；切分、删除、拖动裁剪、移动播放头或点停止时，都会立即停止正在播放的音频预览，不会出现画面停了声音还在响。音频预览的播放头与声音同步，预览时长也随音频片段裁剪实时变化。
- **失败可排查**：ffmpeg 失败弹窗会显示退出码与末条错误，完整日志写入项目 `temp` 目录；预览改用唯一临时文件，合成先写临时成片再原子替换，避免文件被播放器占用。
- **四语界面**：窗口右上角有 `language` 按钮，可切换 中文 / 日本語 / English / Русский；界面文字、提示与弹窗即时翻译，语言偏好保存到项目目录下的 `settings.json`。
- **工程保存 / 打开**：把视频、音频、音量、片段编排和字幕内容存成 JSON，下次继续编辑。
- **预览播放**：合成完成后可直接播放、暂停、拖动进度，支持打开成品或定位到文件夹。

## 下载

到 [Releases](https://github.com/martin-qiuzhiyu/MCFurnaceMerger/releases/latest) 下载最新版：

- `MCFurnaceMerger.exe`：单文件主程序，内置 ffmpeg 与语音识别模型，约 373 MB，下载后直接运行即可。
- `MCFurnaceMerger_full.zip.001` ～ `.004`：完整包分卷（GitHub 单附件体积限制），包含主程序、源码、ffmpeg、模型、测试素材与桌面快捷方式。

完整包合并方法：把 5 个分卷放在同一个文件夹，在 Windows 终端执行：

```cmd
copy /b MCFurnaceMerger_full.zip.001+MCFurnaceMerger_full.zip.002+MCFurnaceMerger_full.zip.003+MCFurnaceMerger_full.zip.004 MCFurnaceMerger_full.zip
```

解压后双击 `MCFurnaceMerger.exe` 即可。适用系统：Windows 10 / 11 64 位。exe 内置运行库，无需额外安装 Python 或 ffmpeg。

## 使用

1. 运行 `MCFurnaceMerger.exe`。
2. 左侧点击或拖入视频与音频（MP3 / WAV 等）。
3. 需要字幕时点「自动识别」或「导入 SRT」，识别不准可双击列表里的字幕直接改字；需要剪辑时在音频轨上切分、拖动、裁剪片段。
4. 调节视频原声与新增音频音量，设置成品路径（默认自动按版本命名）。
5. 点「开始合成」，完成后在右侧预览并打开成品。

## 从源码运行

依赖：Python 3.13、PySide6（Essentials + Addons）、imageio-ffmpeg、faster-whisper、ctranslate2、av、onnxruntime。

```bash
python -m pip install PySide6-Essentials PySide6-Addons imageio-ffmpeg faster-whisper
python furnace_merger.py
```

打包为单文件 exe：

```bash
python -m PyInstaller --noconfirm --onefile --windowed --name MCFurnaceMerger ^
  --add-binary "ffmpeg.exe;." ^
  --add-data "models/faster-whisper-base;models/faster-whisper-base" ^
  --collect-data faster_whisper ^
  --hidden-import PySide6.QtMultimedia --hidden-import PySide6.QtMultimediaWidgets ^
  --hidden-import faster_whisper --hidden-import ctranslate2 --hidden-import av ^
  --hidden-import onnxruntime ^
  furnace_merger.py
```

## 许可

仅供个人学习与使用。
