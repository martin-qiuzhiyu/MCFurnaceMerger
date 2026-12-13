# -*- coding: utf-8 -*-
"""MC 熔炉风格：视频 + 音频合成工具。"""

import copy
import json
import os
import re
import subprocess
import sys
import uuid
from pathlib import Path

from PySide6.QtCore import (
    QPoint,
    QRect,
    QThread,
    QTimer,
    QUrl,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QCursor,
    QDragEnterEvent,
    QDropEvent,
    QFont,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
    QPolygon,
)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QListWidget,
    QListWidgetItem,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def resource_path(name: str) -> Path:
    """开发环境与 PyInstaller onefile 下都能找到随包资源。"""
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    else:
        base = Path(__file__).resolve().parent
    p = base / name
    if p.exists():
        return p
    return Path(name)


def ffmpeg_exe() -> str:
    p = resource_path("ffmpeg.exe")
    if p.exists():
        return str(p)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FFMPEG = ffmpeg_exe()

NO_WINDOW = 0
if sys.platform == "win32":
    NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def runtime_temp_dir() -> Path:
    """返回当前运行环境下的 temp 目录（exe 与源码运行都在 D 盘项目侧）。"""
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    target = base / "temp"
    target.mkdir(parents=True, exist_ok=True)
    return target


class I18N:
    """轻量界面多语言：中文源文本 -> 当前语言文本。"""

    current = "zh"
    applying = False
    native_names = {
        "zh": "中文",
        "ja": "日本語",
        "en": "English",
        "ru": "Русский",
    }
    translations = {
        "zh": {},
        "ja": {
            "⛏  熔炉合成台  <span style='color:#9a9a9a;font-size:11px;'>视频在上 · 音频在下 · 合成成片</span>": "⛏  るつぼ合成台  <span style='color:#9a9a9a;font-size:11px;'>上に動画 · 下に音声 · 合成して完成</span>",
            "MC 熔炉合成器 · 视频 + 音频": "MC るつぼ合成器 · 動画 + 音声",
            "① 原料槽": "① 材料スロット",
            "② 音量调节": "② 音量調整",
            "③ 字幕台（独立识别 · 央视样式 · 居中白字）": "③ 字幕台（独立認識 · CCTV風 · 中央白字）",
            "④ 成品路径（自动按版本命名，原视频保留）": "④ 出力先（自動バージョン名、元動画は保持）",
            "④ 成品预览": "④ 出力プレビュー",
            "视频素材（上层）": "動画素材（上層）",
            "音频素材（下层）": "音声素材（下層）",
            "视频文件 (*.mp4 *.mkv *.avi *.mov *.flv *.webm *.wmv *.m4v)": "動画ファイル (*.mp4 *.mkv *.avi *.mov *.flv *.webm *.wmv *.m4v)",
            "音频文件 (*.mp3 *.wav *.m4a *.aac *.flac *.ogg)": "音声ファイル (*.mp3 *.wav *.m4a *.aac *.flac *.ogg)",
            "点击选择，或把文件拖到这里": "クリックして選択、またはここにドラッグ",
            "选择视频素材（上层）": "動画素材（上層）を選択",
            "选择音频素材（下层）": "音声素材（下层）を選択",
            "格式不对": "形式が違います",
            "不支持": "は対応していません",
            "无扩展名": "拡張子なし",
            "视频原声": "動画の元音声",
            "新增音频": "追加音声",
            "识别音源": "認識音源",
            "视频原声（只需视频即可识别）": "動画の元音声（動画のみで認識可）",
            "成品视频（最近一次合成）": "完成動画（最新の合成）",
            "成品视频": "完成動画",
            "可脱离合成独立使用：只放入视频即可从视频原声识别字幕": "合成とは独立して使用可能：動画だけで元音声から字幕を認識できます",
            "烧录字幕": "字幕を焼き込む",
            "一键识别全片": "全体を一括認識",
            "识别中…": "認識中…",
            "开始识别": "認識開始",
            "停止识别": "認識停止",
            "导入 SRT": "SRTを読込",
            "清除": "クリア",
            "区间识别：移动播放头到起点点“开始识别”，到终点点“停止识别”（结果追加到字幕轨）｜双击字幕文字可直接修改": "区間認識：再生ヘッドを開始位置で「認識開始」、終了位置で「認識停止」（結果は字幕トラックに追加）｜字幕文字はダブルクリックで直接編集",
            "双击字幕文字可直接修改；时间不变，修改后自动更新字幕轨和成品": "字幕文字はダブルクリックで直接編集可能。時間は変わらず、字幕トラックと出力に自動反映されます",
            "尚未识别字幕": "字幕はまだ認識されていません",
            "双击修改文字，时间保持不变": "ダブルクリックで文字を編集、時間はそのまま",
            "选择视频后自动生成": "動画選択後に自動生成",
            "更改": "変更",
            "▶  开始合成": "▶  合成開始",
            "⏳ 合成中…": "⏳ 合成中…",
            "打开成品": "出力を開く",
            "保存工程": "プロジェクト保存",
            "打开工程": "プロジェクトを開く",
            "等待放入原料…": "材料を待っています…",
            "合成完成后，成品视频会在这里播放": "合成完了後、ここで出力動画を再生できます",
            "▶ 播放": "▶ 再生",
            "⏸ 暂停": "⏸ 一時停止",
            "在文件夹中显示": "フォルダーで表示",
            "切分": "分割",
            "删除片段": "セグメント削除",
            "复制片段": "セグメント複製",
            "从此刻播放": "この位置から再生",
            "↶ 撤销": "↶ 元に戻す",
            "↷ 重做": "↷ やり直し",
            "还原轨道": "トラックを復元",
            "提示：拖动片段移动 · 拖两端裁剪 · 右键删除/切分/复制 · 双击轨道播放": "ヒント：ドラッグで移動 · 両端で長さ調整 · 右クリックで削除/分割/複製 · ダブルクリックで再生",
            "状态：空闲": "状態：待機",
            "状态：": "状態：",
            "视频轨": "動画トラック",
            "音频轨": "音声トラック",
            "字幕轨": "字幕トラック",
            "视频": "動画",
            "片段": "セグメント",
            "自动识别后显示字幕片段": "認識すると字幕セグメントが表示されます",
            "在此处切分": "ここで分割",
            "从此刻播放音频": "この位置から音声を再生",
            "该视频没有音轨，视频原声调节不可用": "この動画には音声トラックがありません。動画の元音声調整は使用できません",
            "时长 ": "長さ ",
            "含原声": "元音声あり",
            "无原声": "元音声なし",
            "波形已载入": "波形を読み込みました",
            "原料已就位，原视频不会被改动": "材料の準備完了。元動画は変更されません",
            "原料已就位，可以开始合成": "材料の準備完了。合成を開始できます",
            "状态：就绪": "状態：準備完了",
            "状态：就绪，可拖动轨道或切分音乐": "状態：準備完了。トラックのドラッグや音楽の分割ができます",
            "保存成品": "出力を保存",
            "成品.mp4": "出力.mp4",
            "MP4 视频 (*.mp4)": "MP4動画 (*.mp4)",
            "缺少原料": "材料がありません",
            "请先选择视频文件": "先に動画ファイルを選択してください",
            "请先选择音频文件": "先に音声ファイルを選択してください",
            "缺少输出路径": "出力先がありません",
            "请设置成品保存路径": "出力先を設定してください",
            "不能覆盖原视频": "元動画を上書きできません",
            "成品路径不能与原视频相同，原视频会被保留": "出力先は元動画と同じにできません。元動画は保持されます",
            "状态：熔炉点火中…": "状態：るつぼ点火中…",
            "状态：正在合成…": "状態：合成中…",
            "（原视频已保留）": "（元動画は保持）",
            "合成完成": "合成完了",
            "已取消": "キャンセルしました",
            "成品写入失败：": "出力の書き込みに失敗：",
            "合成失败": "合成失敗",
            "无法启动 ffmpeg：": "ffmpeg を起動できません：",
            "ffmpeg 合成失败": "ffmpeg 合成失敗",
            "退出码": "終了コード",
            "完整日志：": "完全ログ：",
            "ffmpeg 未输出错误详情": "ffmpeg はエラー詳細を出力しませんでした",
            "已撤销": "元に戻しました",
            "已重做": "やり直しました",
            "已删除片段": "セグメントを削除しました",
            "秒": "秒",
            "已复制片段到右侧": "セグメントを右側に複製しました",
            "音频轨已编排为": "音声トラックは",
            "段": "セグメント",
            "音乐已切分": "音楽を分割しました",
            "无法切分": "分割できません",
            "请把播放头拖到音频片段内部，或右键片段选择“在此处切分”。": "再生ヘッドを音声セグメント内に移動するか、右クリックで「ここで分割」を選んでください。",
            "音频轨已还原为完整音乐": "音声トラックを元の音楽に戻しました",
            "预览失败": "プレビュー失敗",
            "无法生成编排预览：": "編排プレビューを生成できません：",
            "音频编排预览生成失败": "音声編排プレビューの生成に失敗",
            "缺少音频": "音声がありません",
            "状态：从 ": "状態：",
            "秒开始播放音频": "秒から音声を再生",
            "状态：字幕文字不能为空，已恢复原文": "状態：字幕文字を空にできません。元の文字に戻しました",
            "状态：已修改第": "状態：",
            "条字幕文字": "番目の字幕文字を変更しました",
            "自动字幕组件不可用：": "自動字幕コンポーネントが使用できません：",
            "无法从该素材中提取音轨": "この素材から音声トラックを抽出できません",
            "该区间没有识别到语音内容": "この区間では音声が認識されませんでした",
            "识别完成，共": "認識完了、合計",
            "条字幕": "件の字幕",
            "字幕识别失败：": "字幕認識失敗：",
            "状态：正在离线识别语音并生成字幕…": "状態：オフラインで音声を認識し字幕を生成中…",
            "缺少素材": "素材がありません",
            "当前音源不可用。可只放入视频，然后选择“视频原声”即可独立识别字幕。": "現在の音源は使用できません。動画のみを入れ、「動画の元音声」を選べば字幕を単独で認識できます。",
            "正在识别全片…": "全体を認識中…",
            "状态：字幕识别中…": "状態：字幕認識中…",
            "请先选择可识别的素材（视频即可）": "認識可能な素材を選択してください（動画のみで可）",
            "区间起点 ": "区間開始 ",
            "移动播放头到终点后点“停止识别”": "再生ヘッドを終了位置に移動して「認識停止」を押してください",
            "状态：已标记识别起点 ": "状態：認識開始点をマークしました ",
            "当前音源不可用，无法识别区间": "現在の音源は使用できず、区間を認識できません",
            "区间无效": "区間が無効です",
            "终点需在起点之后，请先移动播放头": "終了点は開始点より後にしてください。再生ヘッドを移動してください",
            "正在识别 ": "認識中 ",
            "状态：区间字幕识别中…": "状態：区間字幕認識中…",
            "导入字幕": "字幕を読込",
            "字幕文件 (*.srt *.txt)": "字幕ファイル (*.srt *.txt)",
            "读取失败": "読込失敗",
            "导入失败": "読込失敗",
            "没有在文件中找到有效的 SRT 字幕": "有効な SRT 字幕が見つかりませんでした",
            "已导入": "読込みました",
            "工程已载入": "プロジェクトを読み込みました",
            "状态：字幕已清除": "状態：字幕をクリアしました",
            "熔炉工程.json": "るつぼプロジェクト.json",
            "工程文件 (*.json)": "プロジェクトファイル (*.json)",
            "状态：工程已保存到": "状態：プロジェクトを保存しました ",
            "保存失败": "保存失敗",
            "打开失败": "読込失敗",
            "状态：工程已载入": "状態：プロジェクトを読み込みました",
            "熔炼版": "精錬版",
            "language": "language",
        },
        "en": {
            "⛏  熔炉合成台  <span style='color:#9a9a9a;font-size:11px;'>视频在上 · 音频在下 · 合成成片</span>": "⛏  Furnace Bench  <span style='color:#9a9a9a;font-size:11px;'>Video on top · Audio below · Merge into one</span>",
            "MC 熔炉合成器 · 视频 + 音频": "MC Furnace Merger · Video + Audio",
            "① 原料槽": "① Ingredient Slots",
            "② 音量调节": "② Volume",
            "③ 字幕台（独立识别 · 央视样式 · 居中白字）": "③ Subtitle Station (standalone · CCTV style · centered white)",
            "④ 成品路径（自动按版本命名，原视频保留）": "④ Output Path (auto versioning, source kept)",
            "④ 成品预览": "④ Output Preview",
            "视频素材（上层）": "Video Source (upper)",
            "音频素材（下层）": "Audio Source (lower)",
            "视频文件 (*.mp4 *.mkv *.avi *.mov *.flv *.webm *.wmv *.m4v)": "Video Files (*.mp4 *.mkv *.avi *.mov *.flv *.webm *.wmv *.m4v)",
            "音频文件 (*.mp3 *.wav *.m4a *.aac *.flac *.ogg)": "Audio Files (*.mp3 *.wav *.m4a *.aac *.flac *.ogg)",
            "点击选择，或把文件拖到这里": "Click to choose, or drag a file here",
            "选择视频素材（上层）": "Choose Video Source (upper)",
            "选择音频素材（下层）": "Choose Audio Source (lower)",
            "格式不对": "Wrong Format",
            "不支持": "does not support",
            "无扩展名": "no extension",
            "视频原声": "Video Audio",
            "新增音频": "Added Audio",
            "识别音源": "Recognition source",
            "视频原声（只需视频即可识别）": "Video Audio (video only is enough)",
            "成品视频（最近一次合成）": "Output Video (latest merge)",
            "成品视频": "Output Video",
            "可脱离合成独立使用：只放入视频即可从视频原声识别字幕": "Works independently: drop in a video only to recognize subtitles from its audio",
            "烧录字幕": "Burn subtitles",
            "一键识别全片": "Recognize All",
            "识别中…": "Recognizing…",
            "开始识别": "Start Recognition",
            "停止识别": "Stop Recognition",
            "导入 SRT": "Import SRT",
            "清除": "Clear",
            "区间识别：移动播放头到起点点“开始识别”，到终点点“停止识别”（结果追加到字幕轨）｜双击字幕文字可直接修改": "Range recognition: move the playhead to the start and click Start, then to the end and click Stop (results append to subtitle track) | Double-click a subtitle to edit it",
            "双击字幕文字可直接修改；时间不变，修改后自动更新字幕轨和成品": "Double-click subtitle text to edit; timing stays unchanged and updates the track and output automatically",
            "尚未识别字幕": "No subtitles recognized yet",
            "双击修改文字，时间保持不变": "Double-click to edit text; timing unchanged",
            "选择视频后自动生成": "Auto-generated after choosing a video",
            "更改": "Change",
            "▶  开始合成": "▶  Start Merge",
            "⏳ 合成中…": "⏳ Merging…",
            "打开成品": "Open Output",
            "保存工程": "Save Project",
            "打开工程": "Open Project",
            "等待放入原料…": "Waiting for ingredients…",
            "合成完成后，成品视频会在这里播放": "The output video will play here after merging",
            "▶ 播放": "▶ Play",
            "⏸ 暂停": "⏸ Pause",
            "在文件夹中显示": "Show in Folder",
            "切分": "Split",
            "删除片段": "Delete Clip",
            "复制片段": "Duplicate Clip",
            "从此刻播放": "Play From Here",
            "↶ 撤销": "↶ Undo",
            "↷ 重做": "↷ Redo",
            "还原轨道": "Reset Track",
            "提示：拖动片段移动 · 拖两端裁剪 · 右键删除/切分/复制 · 双击轨道播放": "Tip: drag to move · drag ends to trim · right-click to delete/split/duplicate · double-click to play",
            "状态：空闲": "Status: Idle",
            "状态：": "Status: ",
            "视频轨": "Video Track",
            "音频轨": "Audio Track",
            "字幕轨": "Subtitle Track",
            "视频": "Video",
            "片段": "Clip",
            "自动识别后显示字幕片段": "Subtitle clips appear after recognition",
            "在此处切分": "Split Here",
            "从此刻播放音频": "Play Audio From Here",
            "该视频没有音轨，视频原声调节不可用": "This video has no audio track; video audio volume is unavailable",
            "时长 ": "Duration ",
            "含原声": "with audio",
            "无原声": "no audio",
            "波形已载入": "waveform loaded",
            "原料已就位，原视频不会被改动": "Ingredients ready; source video will not be changed",
            "原料已就位，可以开始合成": "Ingredients ready; you can start merging",
            "状态：就绪": "Status: Ready",
            "状态：就绪，可拖动轨道或切分音乐": "Status: Ready; drag tracks or split music",
            "保存成品": "Save Output",
            "成品.mp4": "Output.mp4",
            "MP4 视频 (*.mp4)": "MP4 Video (*.mp4)",
            "缺少原料": "Missing Ingredients",
            "请先选择视频文件": "Please choose a video file first",
            "请先选择音频文件": "Please choose an audio file first",
            "缺少输出路径": "Missing Output Path",
            "请设置成品保存路径": "Please set an output path",
            "不能覆盖原视频": "Cannot Overwrite Source Video",
            "成品路径不能与原视频相同，原视频会被保留": "Output path cannot be the source video; the source will be preserved",
            "状态：熔炉点火中…": "Status: Lighting the furnace…",
            "状态：正在合成…": "Status: Merging…",
            "（原视频已保留）": "(source video preserved)",
            "合成完成": "Merge complete",
            "已取消": "Cancelled",
            "成品写入失败：": "Failed to write output: ",
            "合成失败": "Merge Failed",
            "无法启动 ffmpeg：": "Cannot start ffmpeg: ",
            "ffmpeg 合成失败": "ffmpeg merge failed",
            "退出码": "exit code",
            "完整日志：": "Full log: ",
            "ffmpeg 未输出错误详情": "ffmpeg produced no error details",
            "已撤销": "Undone",
            "已重做": "Redone",
            "已删除片段": "Deleted clip",
            "秒": "s",
            "已复制片段到右侧": "Clip duplicated to the right",
            "音频轨已编排为": "Audio track arranged into",
            "段": "clips",
            "音乐已切分": "Music split",
            "无法切分": "Cannot Split",
            "请把播放头拖到音频片段内部，或右键片段选择“在此处切分”。": "Move the playhead inside an audio clip, or right-click and choose Split Here.",
            "音频轨已还原为完整音乐": "Audio track restored to full music",
            "预览失败": "Preview Failed",
            "无法生成编排预览：": "Cannot generate arranged preview: ",
            "音频编排预览生成失败": "Failed to generate audio arrangement preview",
            "缺少音频": "Missing Audio",
            "状态：从 ": "Status: play audio from ",
            "秒开始播放音频": "",
            "状态：字幕文字不能为空，已恢复原文": "Status: subtitle text cannot be empty; restored original",
            "状态：已修改第": "Status: updated subtitle #",
            "条字幕文字": "",
            "自动字幕组件不可用：": "Subtitle component unavailable: ",
            "无法从该素材中提取音轨": "Cannot extract audio from this source",
            "该区间没有识别到语音内容": "No speech recognized in this range",
            "识别完成，共": "Recognition done, ",
            "条字幕": "subtitles",
            "字幕识别失败：": "Subtitle recognition failed: ",
            "状态：正在离线识别语音并生成字幕…": "Status: offline speech recognition and subtitle generation…",
            "缺少素材": "Missing Source",
            "当前音源不可用。可只放入视频，然后选择“视频原声”即可独立识别字幕。": "Current source unavailable. Drop in a video only and choose Video Audio to recognize subtitles independently.",
            "正在识别全片…": "Recognizing whole video…",
            "状态：字幕识别中…": "Status: recognizing subtitles…",
            "请先选择可识别的素材（视频即可）": "Please choose a recognizable source (a video is enough)",
            "区间起点 ": "Range start ",
            "移动播放头到终点后点“停止识别”": "Move playhead to the end, then click Stop Recognition",
            "状态：已标记识别起点 ": "Status: recognition start marked at ",
            "当前音源不可用，无法识别区间": "Current source unavailable; cannot recognize range",
            "区间无效": "Invalid Range",
            "终点需在起点之后，请先移动播放头": "End must be after start; move the playhead first",
            "正在识别 ": "Recognizing ",
            "状态：区间字幕识别中…": "Status: recognizing subtitle range…",
            "导入字幕": "Import Subtitles",
            "字幕文件 (*.srt *.txt)": "Subtitle Files (*.srt *.txt)",
            "读取失败": "Read Failed",
            "导入失败": "Import Failed",
            "没有在文件中找到有效的 SRT 字幕": "No valid SRT subtitles found in the file",
            "已导入": "Imported",
            "工程已载入": "Project loaded",
            "状态：字幕已清除": "Status: subtitles cleared",
            "熔炉工程.json": "furnace_project.json",
            "工程文件 (*.json)": "Project Files (*.json)",
            "状态：工程已保存到": "Status: project saved to ",
            "保存失败": "Save Failed",
            "打开失败": "Open Failed",
            "状态：工程已载入": "Status: project loaded",
            "熔炼版": "Refined",
            "language": "language",
        },
        "ru": {
            "⛏  熔炉合成台  <span style='color:#9a9a9a;font-size:11px;'>视频在上 · 音频在下 · 合成成片</span>": "⛏  Печь synthesis  <span style='color:#9a9a9a;font-size:11px;'>Видео сверху · Аудио снизу · Готовый ролик</span>",
            "MC 熔炉合成器 · 视频 + 音频": "MC Печь-синтезатор · Видео + Аудио",
            "① 原料槽": "① Слоты материалов",
            "② 音量调节": "② Регулировка громкости",
            "③ 字幕台（独立识别 · 央视样式 · 居中白字）": "③ Субтитры (отдельное распознавание · стиль CCTV · белый по центру)",
            "④ 成品路径（自动按版本命名，原视频保留）": "④ Путь результата (автонумерация, исходник сохраняется)",
            "④ 成品预览": "④ Предпросмотр результата",
            "视频素材（上层）": "Видео (верхний слот)",
            "音频素材（下层）": "Аудио (нижний слот)",
            "视频文件 (*.mp4 *.mkv *.avi *.mov *.flv *.webm *.wmv *.m4v)": "Видеофайлы (*.mp4 *.mkv *.avi *.mov *.flv *.webm *.wmv *.m4v)",
            "音频文件 (*.mp3 *.wav *.m4a *.aac *.flac *.ogg)": "Аудиофайлы (*.mp3 *.wav *.m4a *.aac *.flac *.ogg)",
            "点击选择，或把文件拖到这里": "Нажмите, чтобы выбрать, или перетащите файл сюда",
            "选择视频素材（上层）": "Выбрать видео (верхний слот)",
            "选择音频素材（下层）": "Выбрать аудио (нижний слот)",
            "格式不对": "Неверный формат",
            "不支持": "не поддерживает",
            "无扩展名": "без расширения",
            "视频原声": "Звук видео",
            "新增音频": "Добавленное аудио",
            "识别音源": "Источник распознавания",
            "视频原声（只需视频即可识别）": "Звук видео (достаточно только видео)",
            "成品视频（最近一次合成）": "Готовое видео (последняя сборка)",
            "成品视频": "Готовое видео",
            "可脱离合成独立使用：只放入视频即可从视频原声识别字幕": "Работает отдельно: достаточно видео, чтобы распознать субтитры по его звуку",
            "烧录字幕": "Врезать субтитры",
            "一键识别全片": "Распознать всё",
            "识别中…": "Распознавание…",
            "开始识别": "Начать распознавание",
            "停止识别": "Остановить распознавание",
            "导入 SRT": "Импорт SRT",
            "清除": "Очистить",
            "区间识别：移动播放头到起点点“开始识别”，到终点点“停止识别”（结果追加到字幕轨）｜双击字幕文字可直接修改": "Распознавание участка: поставьте курсор в начало, нажмите «Начать», затем в конец и «Остановить» (результат добавляется в дорожку субтитров) | Двойной щелчок по тексту — редактирование",
            "双击字幕文字可直接修改；时间不变，修改后自动更新字幕轨和成品": "Двойной щелчок по субтитру редактирует текст; время не меняется, дорожка и результат обновляются автоматически",
            "尚未识别字幕": "Субтитры ещё не распознаны",
            "双击修改文字，时间保持不变": "Двойной щелчок — изменить текст, время сохраняется",
            "选择视频后自动生成": "Создаётся автоматически после выбора видео",
            "更改": "Изменить",
            "▶  开始合成": "▶  Начать сборку",
            "⏳ 合成中…": "⏳ Сборка…",
            "打开成品": "Открыть результат",
            "保存工程": "Сохранить проект",
            "打开工程": "Открыть проект",
            "等待放入原料…": "Ожидание материалов…",
            "合成完成后，成品视频会在这里播放": "После сборки здесь воспроизведётся результат",
            "▶ 播放": "▶ Воспроизвести",
            "⏸ 暂停": "⏸ Пауза",
            "在文件夹中显示": "Показать в папке",
            "切分": "Разделить",
            "删除片段": "Удалить фрагмент",
            "复制片段": "Дублировать фрагмент",
            "从此刻播放": "Воспроизвести отсюда",
            "↶ 撤销": "↶ Отменить",
            "↷ 重做": "↷ Повторить",
            "还原轨道": "Восстановить дорожку",
            "提示：拖动片段移动 · 拖两端裁剪 · 右键删除/切分/复制 · 双击轨道播放": "Подсказка: перетаскивание — перемещение · края — обрезка · правый клик — удалить/разделить/дублировать · двойной клик — воспроизвести",
            "状态：空闲": "Статус: Ожидание",
            "状态：": "Статус: ",
            "视频轨": "Видеодорожка",
            "音频轨": "Аудиодорожка",
            "字幕轨": "Дорожка субтитров",
            "视频": "Видео",
            "片段": "Фрагмент",
            "自动识别后显示字幕片段": "Фрагменты субтитров появятся после распознавания",
            "在此处切分": "Разделить здесь",
            "从此刻播放音频": "Воспроизвести аудио отсюда",
            "该视频没有音轨，视频原声调节不可用": "У этого видео нет аудиодорожки; регулятор звука видео недоступен",
            "时长 ": "Длительность ",
            "含原声": "со звуком",
            "无原声": "без звука",
            "波形已载入": "волна загружена",
            "原料已就位，原视频不会被改动": "Материалы готовы; исходное видео не изменится",
            "原料已就位，可以开始合成": "Материалы готовы; можно начинать сборку",
            "状态：就绪": "Статус: Готово",
            "状态：就绪，可拖动轨道或切分音乐": "Статус: Готово; можно двигать дорожки или делить музыку",
            "保存成品": "Сохранить результат",
            "成品.mp4": "Результат.mp4",
            "MP4 视频 (*.mp4)": "MP4 видео (*.mp4)",
            "缺少原料": "Нет материалов",
            "请先选择视频文件": "Сначала выберите видеофайл",
            "请先选择音频文件": "Сначала выберите аудиофайл",
            "缺少输出路径": "Нет пути результата",
            "请设置成品保存路径": "Укажите путь сохранения",
            "不能覆盖原视频": "Нельзя перезаписать исходное видео",
            "成品路径不能与原视频相同，原视频会被保留": "Путь результата не должен совпадать с исходным видео; исходник сохраняется",
            "状态：熔炉点火中…": "Статус: розжиг печи…",
            "状态：正在合成…": "Статус: сборка…",
            "（原视频已保留）": "(исходное видео сохранено)",
            "合成完成": "Сборка завершена",
            "已取消": "Отменено",
            "成品写入失败：": "Не удалось записать результат: ",
            "合成失败": "Ошибка сборки",
            "无法启动 ffmpeg：": "Не удалось запустить ffmpeg: ",
            "ffmpeg 合成失败": "ffmpeg: ошибка сборки",
            "退出码": "код выхода",
            "完整日志：": "Полный лог: ",
            "ffmpeg 未输出错误详情": "ffmpeg не вывел подробности ошибки",
            "已撤销": "Отменено",
            "已重做": "Повторено",
            "已删除片段": "Фрагмент удалён",
            "秒": "с",
            "已复制片段到右侧": "Фрагмент продублирован вправо",
            "音频轨已编排为": "Аудиодорожка собрана в",
            "段": "фрагментов",
            "音乐已切分": "Музыка разделена",
            "无法切分": "Нельзя разделить",
            "请把播放头拖到音频片段内部，或右键片段选择“在此处切分”。": "Переместите курсор внутрь аудиофрагмента или нажмите правой кнопкой и выберите «Разделить здесь».",
            "音频轨已还原为完整音乐": "Аудиодорожка восстановлена полностью",
            "预览失败": "Ошибка предпросмотра",
            "无法生成编排预览：": "Не удалось создать предпросмотр: ",
            "音频编排预览生成失败": "Не удалось создать предпросмотр аудио",
            "缺少音频": "Нет аудио",
            "状态：从 ": "Статус: воспроизведение аудио с ",
            "秒开始播放音频": "",
            "状态：字幕文字不能为空，已恢复原文": "Статус: текст субтитра не может быть пустым; восстановлен исходный",
            "状态：已修改第": "Статус: изменён субтитр №",
            "条字幕文字": "",
            "自动字幕组件不可用：": "Компонент субтитров недоступен: ",
            "无法从该素材中提取音轨": "Не удалось извлечь аудио из материала",
            "该区间没有识别到语音内容": "В этом интервале речь не распознана",
            "识别完成，共": "Распознавание завершено, ",
            "条字幕": "субтитров",
            "字幕识别失败：": "Ошибка распознавания субтитров: ",
            "状态：正在离线识别语音并生成字幕…": "Статус: автономное распознавание речи и создание субтитров…",
            "缺少素材": "Нет материала",
            "当前音源不可用。可只放入视频，然后选择“视频原声”即可独立识别字幕。": "Текущий источник недоступен. Достаточно видео: выберите «Звук видео» для отдельного распознавания.",
            "正在识别全片…": "Распознавание всего видео…",
            "状态：字幕识别中…": "Статус: распознавание субтитров…",
            "请先选择可识别的素材（视频即可）": "Выберите материал для распознавания (достаточно видео)",
            "区间起点 ": "Начало интервала ",
            "移动播放头到终点后点“停止识别”": "Переместите курсор в конец и нажмите «Остановить»",
            "状态：已标记识别起点 ": "Статус: начало интервала отмечено на ",
            "当前音源不可用，无法识别区间": "Источник недоступен; нельзя распознать интервал",
            "区间无效": "Неверный интервал",
            "终点需在起点之后，请先移动播放头": "Конец должен быть после начала; сначала переместите курсор",
            "正在识别 ": "Распознавание ",
            "状态：区间字幕识别中…": "Статус: распознавание интервала…",
            "导入字幕": "Импорт субтитров",
            "字幕文件 (*.srt *.txt)": "Файлы субтитров (*.srt *.txt)",
            "读取失败": "Ошибка чтения",
            "导入失败": "Ошибка импорта",
            "没有在文件中找到有效的 SRT 字幕": "В файле не найдены корректные SRT-субтитры",
            "已导入": "Импортировано",
            "工程已载入": "Проект загружен",
            "状态：字幕已清除": "Статус: субтитры очищены",
            "熔炉工程.json": "furnace_project.json",
            "工程文件 (*.json)": "Файлы проекта (*.json)",
            "状态：工程已保存到": "Статус: проект сохранён в ",
            "保存失败": "Ошибка сохранения",
            "打开失败": "Ошибка открытия",
            "状态：工程已载入": "Статус: проект загружен",
            "熔炼版": "Рафинированная",
            "language": "language",
        },
    }

    @classmethod
    def set(cls, code: str):
        if code in cls.translations:
            cls.current = code

    @classmethod
    def translate(cls, text):
        if not isinstance(text, str) or not text:
            return text
        if cls.current == "zh":
            return text
        table = cls.translations.get(cls.current, {})
        if text in table:
            return table[text]
        result = text
        for key in sorted((k for k in table if len(k) >= 2), key=len, reverse=True):
            if key in result:
                result = result.replace(key, table[key])
        return result


def language_settings_path() -> Path:
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
    return base / "settings.json"


def load_language_setting() -> str:
    try:
        data = json.loads(language_settings_path().read_text(encoding="utf-8"))
        code = data.get("language", "zh")
        return code if code in I18N.translations else "zh"
    except Exception:
        return "zh"


def save_language_setting(code: str):
    try:
        path = language_settings_path()
        data = {}
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                data = {}
        data["language"] = code
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


I18N.current = load_language_setting()

_PATCHED = {}


def _get_i18n_source(obj, prop: str, default=None):
    """QObject 用 Qt property，QListWidgetItem 等非 QObject 用 Python 属性。"""
    if hasattr(obj, "property"):
        value = obj.property(prop)
    else:
        value = getattr(obj, prop, None)
    return default if value is None else value


def _set_i18n_source(obj, prop: str, value):
    if hasattr(obj, "setProperty"):
        obj.setProperty(prop, value)
    else:
        setattr(obj, prop, value)


def _i18n_value(obj, prop: str, text):
    if I18N.applying:
        src = _get_i18n_source(obj, prop)
        return I18N.translate(src) if src is not None else text
    _set_i18n_source(obj, prop, text)
    return I18N.translate(text)


def _patch_text_setter(cls, prop="_i18n_text_src"):
    original = getattr(cls, "setText")
    _PATCHED[(cls.__name__, "setText")] = original

    def setText(self, text, *args, **kwargs):
        return original(self, _i18n_value(self, prop, text), *args, **kwargs)

    cls.setText = setText


_patch_text_setter(QLabel)
_patch_text_setter(QAbstractButton)
_patch_text_setter(QLineEdit)
_patch_text_setter(QListWidgetItem)


def _patch_property_setter(cls, name, prop):
    original = getattr(cls, name)
    _PATCHED[(cls.__name__, name)] = original

    def setter(self, value, *args, **kwargs):
        return original(self, _i18n_value(self, prop, value), *args, **kwargs)

    setattr(cls, name, setter)


_patch_property_setter(QWidget, "setWindowTitle", "_i18n_title_src")
_patch_property_setter(QWidget, "setToolTip", "_i18n_tip_src")
_patch_property_setter(QWidget, "setStatusTip", "_i18n_statustip_src")
_patch_text_setter(QAction)

_orig_combo_add = QComboBox.addItem
_orig_combo_set = QComboBox.setItemText
_PATCHED[("QComboBox", "addItem")] = _orig_combo_add
_PATCHED[("QComboBox", "setItemText")] = _orig_combo_set


def _combo_sources(combo):
    return list(_get_i18n_source(combo, "_i18n_combo_src", []) or [])


def combo_addItem(self, text, userData=None, *args, **kwargs):
    if isinstance(text, str) and not I18N.applying:
        sources = _combo_sources(self)
        sources.append(text)
        _set_i18n_source(self, "_i18n_combo_src", sources)
        text = I18N.translate(text)
    if userData is None and not args and not kwargs:
        return _orig_combo_add(self, text)
    return _orig_combo_add(self, text, userData, *args, **kwargs)


def combo_setItemText(self, index, text):
    if I18N.applying:
        sources = _combo_sources(self)
        if 0 <= index < len(sources):
            text = I18N.translate(sources[index])
    elif isinstance(text, str):
        sources = _combo_sources(self)
        while len(sources) <= index:
            sources.append("")
        sources[index] = text
        _set_i18n_source(self, "_i18n_combo_src", sources)
        text = I18N.translate(text)
    return _orig_combo_set(self, index, text)


QComboBox.addItem = combo_addItem
QComboBox.setItemText = combo_setItemText

_orig_list_add = QListWidget.addItem
_orig_list_adds = QListWidget.addItems
_PATCHED[("QListWidget", "addItem")] = _orig_list_add
_PATCHED[("QListWidget", "addItems")] = _orig_list_adds
_orig_item_setText = _PATCHED[("QListWidgetItem", "setText")]


def list_addItem(self, item):
    if isinstance(item, str):
        value = I18N.translate(item)
        real = QListWidgetItem(value)
        _set_i18n_source(real, "_i18n_text_src", item)
        return _orig_list_add(self, real)
    if isinstance(item, QListWidgetItem) and _get_i18n_source(item, "_i18n_text_src") is None:
        src = item.text()
        _set_i18n_source(item, "_i18n_text_src", src)
        _orig_item_setText(item, I18N.translate(src))
    return _orig_list_add(self, item)


def list_addItems(self, items):
    for item in items:
        self.addItem(item)


QListWidget.addItem = list_addItem
QListWidget.addItems = list_addItems

_orig_menu_add = QMenu.addAction
_PATCHED[("QMenu", "addAction")] = _orig_menu_add


def menu_addAction(self, *args, **kwargs):
    args = list(args)
    for i, arg in enumerate(args):
        if isinstance(arg, str):
            args[i] = I18N.translate(arg)
            break
    if isinstance(kwargs.get("text"), str):
        kwargs["text"] = I18N.translate(kwargs["text"])
    return _orig_menu_add(self, *args, **kwargs)


QMenu.addAction = menu_addAction

for _box_name in ("warning", "information", "critical", "question"):
    _orig_box = getattr(QMessageBox, _box_name)
    _PATCHED[("QMessageBox", _box_name)] = _orig_box

    def _make_box(orig):
        def box(parent, title, text, *args, **kwargs):
            return orig(parent, I18N.translate(title), I18N.translate(text), *args, **kwargs)
        return box

    setattr(QMessageBox, _box_name, _make_box(_orig_box))

for _dialog_name in ("getOpenFileName", "getSaveFileName"):
    _orig_dialog = getattr(QFileDialog, _dialog_name)
    _PATCHED[("QFileDialog", _dialog_name)] = _orig_dialog

    def _make_dialog(orig):
        def dialog(*args, **kwargs):
            args = list(args)
            if len(args) > 1 and isinstance(args[1], str):
                args[1] = I18N.translate(args[1])
            if len(args) > 3 and isinstance(args[3], str):
                args[3] = I18N.translate(args[3])
            return orig(*args, **kwargs)
        return dialog

    setattr(QFileDialog, _dialog_name, _make_dialog(_orig_dialog))

_orig_draw_text = QPainter.drawText
_PATCHED[("QPainter", "drawText")] = _orig_draw_text


def painter_drawText(self, *args, **kwargs):
    args = tuple(I18N.translate(a) if isinstance(a, str) else a for a in args)
    kwargs = {k: (I18N.translate(v) if isinstance(v, str) else v) for k, v in kwargs.items()}
    return _orig_draw_text(self, *args, **kwargs)


QPainter.drawText = painter_drawText


def retranslate_all(app=None):
    """按已保存的中文源文本，重新翻译当前界面上的所有控件。"""
    app = app or QApplication.instance()
    if app is None:
        return
    I18N.applying = True
    getters = {
        "setText": "text",
        "setWindowTitle": "windowTitle",
        "setToolTip": "toolTip",
        "setStatusTip": "statusTip",
    }
    try:
        for widget in app.allWidgets():
            for prop, method in (
                ("_i18n_text_src", "setText"),
                ("_i18n_title_src", "setWindowTitle"),
                ("_i18n_tip_src", "setToolTip"),
                ("_i18n_statustip_src", "setStatusTip"),
            ):
                source = _get_i18n_source(widget, prop)
                if source is None:
                    getter = getters.get(method)
                    if getter and hasattr(widget, getter):
                        current = getattr(widget, getter)()
                        if isinstance(current, str) and re.search(r"[一-鿿]", current):
                            _set_i18n_source(widget, prop, current)
                            source = current
                if source is not None and hasattr(widget, method):
                    getattr(widget, method)(source)
            if isinstance(widget, QComboBox):
                sources = _combo_sources(widget)
                for index, source in enumerate(sources[:widget.count()]):
                    widget.setItemText(index, source)
            if isinstance(widget, QListWidget):
                for index in range(widget.count()):
                    item = widget.item(index)
                    source = _get_i18n_source(item, "_i18n_text_src")
                    if source is not None:
                        item.setText(source)
    finally:
        I18N.applying = False


def ffmpeg_failure(prefix: str, returncode: int, stderr: str, log_name: str, cmd=None) -> str:
    """把 ffmpeg 的真实错误暴露出来，并落盘完整日志方便排查。"""
    lines = [line.strip() for line in (stderr or "").splitlines() if line.strip()]
    detail = lines[-1] if lines else "ffmpeg 未输出错误详情"
    log_path = runtime_temp_dir() / log_name
    try:
        body = (
            f"returncode={returncode}\n\n"
            f"command:\n{' '.join(str(x) for x in (cmd or []))}\n\n"
            f"stderr:\n{stderr or ''}\n"
        )
        log_path.write_text(body, encoding="utf-8")
        log_hint = f"\n完整日志：{log_path}"
    except Exception:
        log_hint = ""
    return f"{prefix}（退出码 {returncode}）：{detail[:400]}{log_hint}"


def probe_media(path: str):
    """返回 (duration_seconds, has_audio_stream)。"""
    try:
        result = subprocess.run(
            [FFMPEG, "-hide_banner", "-i", path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="ignore",
            creationflags=NO_WINDOW,
            timeout=30,
        )
        info = result.stderr or ""
    except Exception:
        return 0.0, True

    duration = 0.0
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", info)
    if m:
        h, minute, sec = m.groups()
        duration = int(h) * 3600 + int(minute) * 60 + float(sec)

    has_audio = bool(re.search(r"Stream #\d+:\d+.*Audio:\s", info))
    return duration, has_audio


def probe_video_size(path: str):
    """返回视频的 (宽, 高)，失败时返回 (0, 0)。"""
    try:
        result = subprocess.run(
            [FFMPEG, "-hide_banner", "-i", path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="ignore",
            creationflags=NO_WINDOW, timeout=30,
        )
        info = result.stderr or ""
    except Exception:
        return 0, 0
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", info)
    if not m:
        return 0, 0
    return int(m.group(1)), int(m.group(2))


def compute_waveform(path: str, points: int = 1200):
    """解码音频为单声道低采样率 PCM，返回 (时长, 峰值列表)。"""
    if not path:
        return 0.0, []
    try:
        result = subprocess.run(
            [FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", "2000",
             "-f", "s16le", "pipe:1"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=NO_WINDOW, timeout=120,
        )
    except Exception:
        return 0.0, []
    if result.returncode != 0 or not result.stdout:
        return 0.0, []
    import array
    samples = array.array("h")
    samples.frombytes(result.stdout[:len(result.stdout) // 2 * 2])
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples:
        return 0.0, []
    duration = len(samples) / 2000.0
    peaks = []
    bucket = max(1, len(samples) // points)
    for i in range(0, len(samples), bucket):
        chunk = samples[i:i + bucket]
        if not chunk:
            break
        peaks.append(min(1.0, max(abs(v) for v in chunk) / 32768.0))
    return duration, peaks


def fmt_time(ms: float) -> str:
    if ms < 0:
        ms = 0
    total = int(ms / 1000)
    m, s = divmod(total, 60)
    return f"{m:02d}:{s:02d}"


def next_version_path(video_path: str) -> str:
    """生成下一个版本文件名：原名（熔炼版【1】）.mp4 / 【2】.mp4 ...
    源视频在 C 盘时，默认成品改存到 D:\\MCFurnaceMerger\\成品，避免写入 C 盘。"""
    video = Path(video_path)
    out_dir = video.parent
    drive = os.path.splitdrive(str(video.parent))[0].lower()
    if drive == "c:" and Path("D:/").exists():
        out_dir = Path("D:/MCFurnaceMerger/成品")
    out_dir.mkdir(parents=True, exist_ok=True)
    index = 1
    label = I18N.translate("熔炼版")
    while True:
        candidate = out_dir / f"{video.stem}（{label}【{index}】）.mp4"
        if not candidate.exists():
            return str(candidate)
        index += 1


# ---------------------------------------------------------------------------
# 熔炉进度箭头
# ---------------------------------------------------------------------------

class FurnaceArrow(QWidget):
    """MC 熔炉风格的箭头：内部灰白填充表示进度，像素高光会流动。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(126, 66)
        self._progress = 0.0
        self._active = False
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(55)

    def _tick(self):
        self._phase = (self._phase + 1) % 240
        self.update()

    def set_progress(self, value: float):
        self._progress = max(0.0, min(1.0, value))
        self.update()

    def set_active(self, active: bool):
        self._active = active
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        w, h = self.width(), self.height()

        arrow_y = 10
        arrow_h = 42
        shaft_w = w - 34
        top = arrow_y + 7
        bottom = arrow_y + arrow_h - 7

        outer = QPolygon([
            QPoint(0, top),
            QPoint(shaft_w, top),
            QPoint(shaft_w, arrow_y),
            QPoint(w - 1, arrow_y + arrow_h // 2),
            QPoint(shaft_w, arrow_y + arrow_h),
            QPoint(shaft_w, bottom),
            QPoint(0, bottom),
        ])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#111111"))
        p.drawPolygon(outer)

        inner = QPolygon([
            QPoint(3, top + 3),
            QPoint(shaft_w - 3, top + 3),
            QPoint(shaft_w - 3, arrow_y + 5),
            QPoint(w - 7, arrow_y + arrow_h // 2),
            QPoint(shaft_w - 3, arrow_y + arrow_h - 5),
            QPoint(shaft_w - 3, bottom - 3),
            QPoint(3, bottom - 3),
        ])
        p.setBrush(QColor("#787878"))
        p.drawPolygon(inner)

        track = QRect(6, arrow_y + 12, shaft_w - 14, 18)
        p.fillRect(track, QColor("#252525"))

        filled_w = int(track.width() * self._progress)
        if filled_w > 0:
            p.fillRect(QRect(track.x(), track.y(), filled_w, track.height()), QColor("#ededed"))
            p.setClipRect(QRect(track.x(), track.y(), filled_w, track.height()))
            offset = -(self._phase * 3) % 14
            x = track.x() + offset
            while x < track.x() + filled_w + 14:
                p.fillRect(QRect(x, track.y(), 5, track.height()), QColor("#a9a9a9"))
                x += 14
            p.setClipping(False)

        if self._active:
            head_x = track.x() + filled_w
            flicker = (self._phase // 3) % 3
            p.fillRect(QRect(head_x - 3, track.y() + 2 + flicker * 4, 4, 4), QColor("#ffffff"))
            p.fillRect(QRect(head_x - 7, track.y() + 11, 3, 3), QColor("#cfcfcf"))

        # 熔炉火苗：运行时才跳动
        if self._active:
            fx = shaft_w // 2 - 10
            fy = h - 12
            flame = [
                (0, 5, 6, QColor("#ff6a00")),
                (6, 2, 6, QColor("#ffb300")),
                (12, 6, 5, QColor("#ff6a00")),
            ]
            jump = (self._phase // 4) % 3
            for dx, dy, size, color in flame:
                p.fillRect(QRect(fx + dx, fy - dy + jump, size, size), color)

        p.end()


# ---------------------------------------------------------------------------
# 文件槽（可点击 / 拖放）
# ---------------------------------------------------------------------------

def make_slot_icon(kind: str) -> QPixmap:
    pix = QPixmap(56, 56)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing, False)
    p.setPen(Qt.NoPen)

    if kind == "video":
        p.fillRect(QRect(6, 12, 44, 32), QColor("#181818"))
        p.fillRect(QRect(9, 15, 38, 26), QColor("#b9c6d6"))
        for x in (10, 18, 26, 34, 42):
            p.fillRect(QRect(x, 15, 4, 4), QColor("#2b2b2b"))
            p.fillRect(QRect(x, 37, 4, 4), QColor("#2b2b2b"))
        p.fillRect(QRect(23, 23, 12, 10), QColor("#4a90e2"))
        p.fillRect(QRect(36, 26, 8, 4), QColor("#4a90e2"))
    else:
        p.fillRect(QRect(24, 12, 6, 26), QColor("#e0e0e0"))
        p.fillRect(QRect(30, 12, 16, 5), QColor("#e0e0e0"))
        p.fillRect(QRect(42, 14, 4, 14), QColor("#e0e0e0"))
        p.fillRect(QRect(14, 34, 16, 8), QColor("#e0e0e0"))
        p.fillRect(QRect(28, 38, 14, 7), QColor("#e0e0e0"))
        p.fillRect(QRect(17, 37, 11, 4), QColor("#9aa5b1"))
    p.end()
    return pix


class SlotWidget(QFrame):
    fileSelected = Signal(str)

    def __init__(self, title: str, kind: str, file_filter: str, parent=None):
        super().__init__(parent)
        self.title = title
        self.kind = kind
        self.file_filter = file_filter
        self.path = ""
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(104)
        self.setObjectName("slot")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(12)

        icon = QLabel()
        icon.setPixmap(make_slot_icon(kind))
        icon.setFixedSize(56, 56)
        lay.addWidget(icon, 0, Qt.AlignCenter)

        text_lay = QVBoxLayout()
        text_lay.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("color:#c7c7c7;font-weight:bold;")
        self.name_label = QLabel("点击选择，或把文件拖到这里")
        self.name_label.setStyleSheet("color:#8f8f8f;")
        self.name_label.setWordWrap(True)
        self.hint_label = QLabel("")
        self.hint_label.setStyleSheet("color:#6fbf73;font-size:11px;")
        text_lay.addWidget(self.title_label)
        text_lay.addWidget(self.name_label)
        text_lay.addWidget(self.hint_label)
        lay.addLayout(text_lay, 1)

    def mousePressEvent(self, event):
        path, _ = QFileDialog.getOpenFileName(self, f"选择{self.title}", "", self.file_filter)
        if path:
            self.set_path(path)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            self.set_path(urls[0].toLocalFile())

    def set_path(self, path: str):
        ext = Path(path).suffix.lower()
        if self.kind == "video":
            allowed = {".mp4", ".mkv", ".avi", ".mov", ".flv", ".webm", ".wmv", ".m4v"}
        else:
            allowed = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
        if ext not in allowed:
            QMessageBox.warning(self, "格式不对", f"{self.title}不支持 {ext or '无扩展名'} 格式")
            return
        self.path = path
        self.name_label.setText(Path(path).name)
        self.name_label.setStyleSheet("color:#ffffff;")
        self.fileSelected.emit(path)

    def clear(self):
        self.path = ""
        self.name_label.setText("点击选择，或把文件拖到这里")
        self.name_label.setStyleSheet("color:#8f8f8f;")
        self.hint_label.setText("")


# ---------------------------------------------------------------------------
# 音量滑条
# ---------------------------------------------------------------------------

class VolumeRow(QWidget):
    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        self.label = QLabel(label)
        self.label.setFixedWidth(92)
        self.label.setStyleSheet("color:#d0d0d0;")
        row.addWidget(self.label)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 200)
        self.slider.setValue(100)
        self.slider.setTickInterval(25)
        self.slider.setStyleSheet(
            "QSlider::groove:horizontal{background:#1d1d1d;border:2px solid #0d0d0d;height:10px;}"
            "QSlider::handle:horizontal{background:#e8e8e8;border:2px solid #0d0d0d;width:14px;margin:-4px 0;}"
            "QSlider::sub-page:horizontal{background:#8a8a8a;}"
        )
        self.value_label = QLabel("100%")
        self.value_label.setFixedWidth(46)
        self.value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.value_label.setStyleSheet("color:#f5f5f5;font-family:Consolas;")
        self.slider.valueChanged.connect(lambda v: self.value_label.setText(f"{v}%"))
        row.addWidget(self.slider, 1)
        row.addWidget(self.value_label)

    def value(self) -> float:
        return self.slider.value() / 100.0

    def set_enabled(self, enabled: bool, tip: str = ""):
        self.slider.setEnabled(enabled)
        self.label.setEnabled(enabled)
        self.value_label.setEnabled(enabled)
        self.setToolTip(tip if not enabled else "")


# ---------------------------------------------------------------------------
# 双轨时间线
# ---------------------------------------------------------------------------

class TimelineWidget(QWidget):
    """视频轨 / 音频轨 / 字幕轨：拖动、切分、删片段、裁剪两端、波形预览。"""

    seekRequested = Signal(float)
    playRequested = Signal(float)
    segmentsChanged = Signal()
    editStarted = Signal()
    actionRequested = Signal(str, int, float)  # action, segment index, time

    VIDEO_Y, VIDEO_H = 20, 28
    AUDIO_Y, AUDIO_H = 56, 30
    SUB_Y, SUB_H = 92, 24

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(128)
        self.setMinimumWidth(340)
        self.setStyleSheet("background:#262626;border:2px solid #121212;")
        self.setFocusPolicy(Qt.StrongFocus)
        self.video_duration = 0.0
        self.audio_duration = 0.0
        self.segments = []
        self.subtitle_cues = []
        self.playhead = 0.0
        self.waveform = []
        self.wave_duration = 0.0
        self.selected = -1
        self.snap = True
        self._drag_mode = ""
        self._drag_index = -1
        self._drag_start_x = 0.0
        self._drag_snapshot = {}
        self._scrubbing = False

    # ---- 坐标换算 ----

    def _span(self):
        return max(self.width() - 74, 1)

    def _total(self):
        return max(self.video_duration, self.audio_duration, 2.0)

    def _time_at(self, x: float) -> float:
        t = (x - 64) / self._span() * self._total()
        return max(0.0, min(self._total(), t))

    def _x_for(self, t: float) -> float:
        return 64 + t / self._total() * self._span()

    def _segment_rect(self, seg: dict) -> QRect:
        x0 = self._x_for(seg["timeline_start"])
        x1 = self._x_for(seg["timeline_start"] + seg["duration"])
        return QRect(int(x0), self.AUDIO_Y, max(3, int(x1 - x0)), self.AUDIO_H)

    def _snap_time(self, t: float) -> float:
        if not self.snap:
            return round(t, 3)
        candidates = [self.playhead, round(t)]
        for seg in self.segments:
            candidates += [seg["timeline_start"], seg["timeline_start"] + seg["duration"]]
        for c in candidates:
            if c >= 0 and abs(t - c) <= 0.12:
                return round(c, 3)
        return round(t, 3)

    def _segment_at(self, x: float, y: float):
        if not (self.AUDIO_Y - 2 <= y <= self.AUDIO_Y + self.AUDIO_H + 2):
            return -1
        for i in range(len(self.segments) - 1, -1, -1):
            if self._segment_rect(self.segments[i]).adjusted(-2, -2, 2, 2).contains(int(x), int(y)):
                return i
        return -1

    # ---- 外部更新 ----

    def set_segments(self, segments):
        self.segments = [dict(s) for s in segments]
        if self.selected >= len(self.segments):
            self.selected = -1
        self.update()

    def set_playhead(self, seconds: float):
        self.playhead = max(0.0, min(self._total(), seconds))
        self.update()

    def set_durations(self, video_duration: float, audio_duration: float):
        self.video_duration = max(0.0, video_duration)
        self.audio_duration = max(0.0, audio_duration)
        self.playhead = min(self.playhead, self._total())
        self.update()

    def set_waveform(self, peaks, duration: float):
        self.waveform = list(peaks or [])
        self.wave_duration = max(0.0, duration)
        self.update()

    def set_subtitle_cues(self, cues):
        self.subtitle_cues = list(cues or [])
        self.update()

    # ---- 鼠标交互 ----

    def mousePressEvent(self, event):
        pos = event.position()
        x, y = pos.x(), pos.y()
        if event.button() == Qt.RightButton:
            i = self._segment_at(x, y)
            if i >= 0:
                self.selected = i
                self.update()
            return
        i = self._segment_at(x, y)
        if i >= 0:
            self.selected = i
            seg = self.segments[i]
            rect = self._segment_rect(seg)
            self._drag_index = i
            self.editStarted.emit()
            self._drag_start_x = x
            self._drag_snapshot = dict(seg)
            self._drag_mode = "move"
            if rect.width() > 16:
                if abs(x - rect.left()) <= 7:
                    self._drag_mode = "trim_left"
                elif abs(x - rect.right()) <= 7:
                    self._drag_mode = "trim_right"
            self.update()
            return
        self.selected = -1
        self._scrubbing = True
        t = self._time_at(x)
        self.playhead = t
        self.seekRequested.emit(t)
        self.update()

    def mouseMoveEvent(self, event):
        pos = event.position()
        x = pos.x()
        if self._drag_index >= 0 and self._drag_mode:
            seg = self.segments[self._drag_index]
            snap = dict(self._drag_snapshot)
            delta = (x - self._drag_start_x) / self._span() * self._total()
            if self._drag_mode == "move":
                start = self._snap_time(snap["timeline_start"] + delta)
                seg["timeline_start"] = round(
                    max(0.0, min(self._total() - seg["duration"], start)), 3
                )
            elif self._drag_mode == "trim_left":
                start = self._snap_time(snap["timeline_start"] + delta)
                end = snap["timeline_start"] + snap["duration"]
                start = max(0.0, snap["timeline_start"] - snap["source_start"], start, end - 0.05)
                shift = start - snap["timeline_start"]
                seg["source_start"] = round(snap["source_start"] + shift, 3)
                seg["duration"] = round(snap["duration"] - shift, 3)
                seg["timeline_start"] = round(start, 3)
            elif self._drag_mode == "trim_right":
                end = self._snap_time(snap["timeline_start"] + snap["duration"] + delta)
                limit = snap["timeline_start"] + snap["duration"]
                if self.audio_duration > 0:
                    limit = snap["timeline_start"] + max(0.05, self.audio_duration - snap["source_start"])
                end = max(snap["timeline_start"] + 0.05, min(end, limit))
                seg["duration"] = round(end - snap["timeline_start"], 3)
            self.segmentsChanged.emit()
            self.update()
            return
        if self._scrubbing:
            self.playhead = self._time_at(x)
            self.seekRequested.emit(self.playhead)
            self.update()
            return
        hover = self._segment_at(x, pos.y())
        if hover >= 0:
            rect = self._segment_rect(self.segments[hover])
            if rect.width() > 16 and (abs(x - rect.left()) <= 7 or abs(x - rect.right()) <= 7):
                self.setCursor(QCursor(Qt.SizeHorCursor))
            else:
                self.setCursor(QCursor(Qt.OpenHandCursor))
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, event):
        self._drag_mode = ""
        self._drag_index = -1
        self._scrubbing = False
        self.update()

    def mouseDoubleClickEvent(self, event):
        self.playRequested.emit(self._time_at(event.position().x()))

    def contextMenuEvent(self, event):
        x, y = event.position().x(), event.position().y()
        i = self._segment_at(x, y)
        if i < 0:
            return
        self.selected = i
        self.update()
        t = self._time_at(x)
        menu = QMenu(self)
        menu.addAction("在此处切分", lambda: self.actionRequested.emit("split", i, t))
        menu.addAction("删除片段", lambda: self.actionRequested.emit("delete", i, t))
        menu.addAction("复制片段", lambda: self.actionRequested.emit("duplicate", i, t))
        menu.addSeparator()
        menu.addAction("从此刻播放音频", lambda: self.actionRequested.emit("play", i, t))
        menu.exec(event.globalPosition().toPoint())

    def keyPressEvent(self, event):
        if self.selected < 0 or self.selected >= len(self.segments):
            super().keyPressEvent(event)
            return
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.actionRequested.emit("delete", self.selected, self.playhead)
        elif event.key() == Qt.Key_S:
            self.actionRequested.emit("split", self.selected, self.playhead)
        else:
            super().keyPressEvent(event)

    # ---- 绘制 ----

    def _draw_waveform(self, p, rect, seg):
        if not self.waveform or self.wave_duration <= 0:
            return
        cy = rect.center().y()
        half = max(3, rect.height() // 2 - 4)
        x0, x1 = rect.left() + 1, rect.right() - 1
        for x in range(x0, x1):
            t = (x - x0) / max(1, x1 - x0) * seg["duration"] + seg["source_start"]
            idx = int(t / self.wave_duration * len(self.waveform))
            if 0 <= idx < len(self.waveform):
                amp = max(1.0, self.waveform[idx] * half)
                color = QColor("#cfe4f7") if idx % 2 == 0 else QColor("#a9cbea")
                p.fillRect(QRect(x, int(cy - amp), 1, int(amp * 2)), color)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        p.fillRect(self.rect(), QColor("#262626"))
        p.setPen(Qt.NoPen)

        total = self._total()
        x0, x1 = 64, self.width() - 10
        span = max(x1 - x0, 1)

        step = max(1, int(total // 8) or 1)
        p.setFont(self.font())
        for sec in range(0, int(total) + 1, step):
            x = int(x0 + sec / total * span)
            p.fillRect(QRect(x, 4, 1, 12), QColor("#8a8a8a"))
            p.setPen(QColor("#a5a5a5"))
            p.drawText(QRect(x - 18, 0, 36, 16), Qt.AlignCenter, fmt_time(sec * 1000))
            p.setPen(Qt.NoPen)

        p.setPen(QColor("#cfcfcf"))
        p.drawText(QRect(2, self.VIDEO_Y, 60, self.VIDEO_H), Qt.AlignCenter, "视频轨")
        p.drawText(QRect(2, self.AUDIO_Y, 60, self.AUDIO_H), Qt.AlignCenter, "音频轨")
        p.drawText(QRect(2, self.SUB_Y, 60, self.SUB_H), Qt.AlignCenter, "字幕轨")
        p.setPen(Qt.NoPen)

        p.fillRect(QRect(x0, self.VIDEO_Y, span, self.VIDEO_H), QColor("#3a3a3a"))
        if self.video_duration > 0:
            vw = int(self.video_duration / total * span)
            p.fillRect(QRect(x0, self.VIDEO_Y, vw, self.VIDEO_H), QColor("#6f6f6f"))
            for x in range(x0, x0 + vw, 14):
                p.fillRect(QRect(x, self.VIDEO_Y, 3, self.VIDEO_H), QColor("#575757"))
            p.setPen(QColor("#e2e2e2"))
            p.drawText(QRect(x0 + 6, self.VIDEO_Y, max(0, vw - 12), self.VIDEO_H),
                       Qt.AlignLeft | Qt.AlignVCenter, "视频")
            p.setPen(Qt.NoPen)

        p.fillRect(QRect(x0, self.AUDIO_Y, span, self.AUDIO_H), QColor("#1b1b1b"))
        for i, seg in enumerate(self.segments):
            rect = self._segment_rect(seg)
            color = QColor("#4f78a8") if i % 2 == 0 else QColor("#5a8bbd")
            if i == self.selected:
                color = QColor("#6fa8e0")
            p.fillRect(rect, color)
            self._draw_waveform(p, rect, seg)
            p.fillRect(QRect(rect.x(), rect.y(), rect.width(), 3), QColor("#a9cbea"))
            p.setPen(QColor("#ffffff") if i == self.selected else QColor("#101010"))
            p.drawRect(rect)
            if i == self.selected:
                p.fillRect(QRect(rect.left(), rect.y(), 5, rect.height()), QColor("#e8f4ff"))
                p.fillRect(QRect(rect.right() - 4, rect.y(), 5, rect.height()), QColor("#e8f4ff"))
            p.setPen(QColor("#101010"))
            if rect.width() > 46:
                p.drawText(rect.adjusted(5, 0, -5, 0), Qt.AlignLeft | Qt.AlignVCenter, f"片段{i + 1}")
            p.setPen(Qt.NoPen)

        p.fillRect(QRect(x0, self.SUB_Y, span, self.SUB_H), QColor("#1b1b1b"))
        for cue in self.subtitle_cues:
            cx0 = self._x_for(cue.get("start", 0.0))
            cx1 = self._x_for(cue.get("end", 0.0))
            p.fillRect(QRect(int(cx0), self.SUB_Y + 4, max(2, int(cx1 - cx0)), self.SUB_H - 8),
                       QColor("#8a6fb5"))
        if not self.subtitle_cues:
            p.setPen(QColor("#6f6f6f"))
            p.drawText(QRect(x0, self.SUB_Y, span, self.SUB_H), Qt.AlignCenter, "自动识别后显示字幕片段")
            p.setPen(Qt.NoPen)

        hx = int(self._x_for(self.playhead))
        p.fillRect(QRect(hx, 14, 2, self.SUB_Y + self.SUB_H - 10), QColor("#ff5a5a"))
        head = QPolygon([QPoint(hx - 5, 8), QPoint(hx + 7, 8), QPoint(hx, 17)])
        p.setBrush(QColor("#ff5a5a"))
        p.drawPolygon(head)
        p.end()


def arranged_audio_filter(segments, volume, audio_pad="1:a", video_pad=None, video_volume=1.0, pad=True):
    """按片段编排生成 ffmpeg 音频滤镜，返回 (滤镜串, 输出标签)。"""
    parts = []
    n = max(1, len(segments))
    parts.append(f"[{audio_pad}]asplit={n}" + "".join(f"[src{i}]" for i in range(n)))
    labels = []
    for i, seg in enumerate(segments):
        start = max(0.0, float(seg["source_start"]))
        duration = max(0.05, float(seg["duration"]))
        delay = max(0.0, float(seg["timeline_start"]))
        chain = f"[src{i}]atrim=start={start:.3f}:end={start + duration:.3f},asetpts=PTS-STARTPTS"
        if delay > 0.005:
            ms = int(round(delay * 1000))
            chain += f",adelay={ms}|{ms}"
        chain += f"[seg{i}]"
        parts.append(chain)
        labels.append(f"[seg{i}]")

    if n > 1:
        parts.append("".join(labels) + f"amix=inputs={n}:duration=longest:normalize=0[amixed]")
        mixed = "[amixed]"
    else:
        mixed = labels[0]

    tail = ",apad" if pad else ""
    parts.append(f"{mixed}volume={volume:.3f}{tail}[aa]")
    if video_pad:
        parts.append(f"[{video_pad}]volume={video_volume:.3f}[va]")
        parts.append("[va][aa]amix=inputs=2:duration=longest:normalize=0[aout]")
        out = "[aout]"
    else:
        out = "[aa]"
    return ";".join(parts), out


# ---------------------------------------------------------------------------
# 字幕识别与央视样式
# ---------------------------------------------------------------------------

def ass_time(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int(seconds % 3600 // 60)
    s = seconds % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"


def wrap_subtitle(text: str, max_chars: int = 18) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    text = text.replace("{", "(").replace("}", ")").replace("\\", "")
    if len(text) <= max_chars:
        return text
    lines, current = [], ""
    for ch in text:
        current += ch
        if len(current) >= max_chars:
            lines.append(current)
            current = ""
    if current:
        lines.append(current)
    return "\\N".join(lines[:2])


def write_cctv_ass(cues, target: str, width: int = 1920, height: int = 1080) -> str:
    """生成居中、纯白字、黑描边、微软雅黑的央视新闻联播式字幕。"""
    width = width if width >= 640 else 1920
    height = height if height >= 360 else 1080
    font_size = max(20, int(height * 0.052))
    margin_v = max(18, int(height * 0.085))
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {width}\n"
        f"PlayResY: {height}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n"
        "YCbCr Matrix: TV.709\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding\n"
        f"Style: CCTV,Microsoft YaHei,{font_size},&H00FFFFFF,&H00FFFFFF,"
        f"&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,2.5,0,2,30,30,{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = [header]
    for cue in cues:
        start = ass_time(cue.get("start", 0.0))
        end = ass_time(max(cue.get("end", 0.0), cue.get("start", 0.0) + 0.6))
        text = wrap_subtitle(cue.get("text", ""))
        if text:
            lines.append(f"Dialogue: 0,{start},{end},CCTV,,0,0,0,,{text}\n")
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(lines), encoding="utf-8-sig")
    return str(path)


def extract_asr_audio(source: str, start: float, end, target: str) -> bool:
    """把任意视频/音频在指定区间内转成 16k 单声道 wav，供 whisper 识别。"""
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    if start > 0.01:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", source]
    if start > 0.01:
        cmd += ["-ss", "0"]
    if end is not None and end > start:
        cmd += ["-t", f"{end - start:.3f}"]
    cmd += ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", target]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=NO_WINDOW, timeout=1800,
        )
    except Exception:
        return False
    if result.returncode != 0:
        return False
    p = Path(target)
    return p.exists() and p.stat().st_size > 44


class SubtitleWorker(QThread):
    """离线语音识别：独立模块，可识别视频原声 / 音频 / 成品的任意区间。"""

    progress = Signal(int)
    finished = Signal(bool, str, list)

    def __init__(self, source_path: str, language: str = "auto",
                 start: float = 0.0, end=None):
        super().__init__()
        self.source_path = source_path
        self.language = language
        self.start_time = max(0.0, float(start or 0.0))
        self.end_time = end
        self._abort = False

    def stop(self):
        self._abort = True

    def run(self):
        try:
            from faster_whisper import WhisperModel
        except Exception as exc:
            self.finished.emit(False, f"自动字幕组件不可用：{exc}", [])
            return
        wav_path = ""
        try:
            base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
            temp_dir = base / "temp"
            temp_dir.mkdir(parents=True, exist_ok=True)
            wav_path = str(temp_dir / f"asr_{os.getpid()}_{int(__import__('time').time() * 1000)}.wav")
            self.progress.emit(3)
            if not extract_asr_audio(self.source_path, self.start_time, self.end_time, wav_path):
                self.finished.emit(False, "无法从该素材中提取音轨", [])
                return
            if self._abort:
                self.finished.emit(False, "已取消", [])
                return

            model_dir = resource_path("models/faster-whisper-base")
            model_ref = str(model_dir) if (model_dir / "model.bin").exists() else "base"
            self.progress.emit(10)
            model = WhisperModel(model_ref, device="cpu", compute_type="int8")
            if self._abort:
                self.finished.emit(False, "已取消", [])
                return
            self.progress.emit(25)
            lang = None if self.language in ("", "auto") else self.language
            segments, _info = model.transcribe(
                wav_path,
                language=lang,
                beam_size=5,
                vad_filter=True,
                # 放宽 VAD，避免长停顿和轻声被当成静音切掉导致检测过短
                vad_parameters={
                    "min_silence_duration_ms": 1200,
                    "speech_pad_ms": 600,
                    "threshold": 0.35,
                },
                no_speech_threshold=0.75,
                condition_on_previous_text=True,
                clip_timestamps="0",
            )
            cues = []
            for seg in segments:
                if self._abort:
                    self.finished.emit(False, "已取消", [])
                    return
                text = (seg.text or "").strip()
                if not text:
                    continue
                s = max(0.0, float(seg.start)) + self.start_time
                e = max(s + 0.6, float(seg.end) + self.start_time)
                cues.append({"start": round(s, 2), "end": round(e, 2), "text": text})
                self.progress.emit(min(95, 25 + int(len(cues) * 3)))
            if not cues:
                self.finished.emit(False, "该区间没有识别到语音内容", [])
                return
            self.progress.emit(100)
            self.finished.emit(True, f"识别完成，共 {len(cues)} 条字幕", cues)
        except Exception as exc:
            self.finished.emit(False, f"字幕识别失败：{exc}", [])
        finally:
            if wav_path:
                try:
                    Path(wav_path).unlink(missing_ok=True)
                except Exception:
                    pass


# ---------------------------------------------------------------------------
# 合成线程
# ---------------------------------------------------------------------------

class MergeWorker(QThread):
    progress = Signal(int)
    finished = Signal(bool, str, str)

    def __init__(self, video, audio, output, video_vol, audio_vol, has_video_audio, duration, segments,
                 subtitle_path=""):
        super().__init__()
        self.video = video
        self.audio = audio
        self.output = output
        self.video_vol = video_vol
        self.audio_vol = audio_vol
        self.has_video_audio = has_video_audio
        self.duration = duration
        self.segments = [dict(s) for s in segments] if segments else []
        self.subtitle_path = subtitle_path
        self._abort = False

    def stop(self):
        self._abort = True

    def _build_command(self, reencode: bool = False):
        segments = self.segments or [{
            "source_start": 0.0,
            "duration": max(self.duration, 0.1),
            "timeline_start": 0.0,
        }]
        filt, out_label = arranged_audio_filter(
            segments,
            self.audio_vol,
            audio_pad="1:a",
            video_pad="0:a" if self.has_video_audio else None,
            video_volume=self.video_vol,
        )

        cmd = [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-nostats", "-progress", "pipe:1",
            "-i", self.video, "-i", self.audio,
        ]
        use_sub = bool(self.subtitle_path and Path(self.subtitle_path).exists())
        if use_sub:
            esc = str(Path(self.subtitle_path)).replace("\\", "/").replace(":", "\\:")
            cmd += ["-vf", f"subtitles='{esc}'"]
        cmd += [
            "-filter_complex", filt,
            "-map", "0:v:0", "-map", out_label,
        ]
        if reencode or use_sub:
            cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
        else:
            cmd += ["-c:v", "copy"]
        cmd += [
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", "-shortest", self.output,
        ]
        return cmd

    def run(self):
        for attempt in range(2):
            if self._abort:
                self.finished.emit(False, "已取消", self.output)
                return
            cmd = self._build_command(reencode=(attempt == 1))
            try:
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="ignore",
                    creationflags=NO_WINDOW,
                    bufsize=1,
                )
            except Exception as exc:
                self.finished.emit(False, f"无法启动 ffmpeg：{exc}", self.output)
                return

            last_progress = 0
            assert proc.stdout is not None
            for line in proc.stdout:
                if self._abort:
                    proc.terminate()
                    break
                line = line.strip()
                if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
                    try:
                        value = float(line.split("=", 1)[1])
                        if self.duration > 0:
                            # ffmpeg 9 的 out_time_us 是微秒；out_time_ms 实际也是微秒
                            percent = int(min(99, value / (self.duration * 1_000_000) * 100))
                            if percent > last_progress:
                                last_progress = percent
                                self.progress.emit(percent)
                    except ValueError:
                        pass

            try:
                stderr = proc.stderr.read() if proc.stderr else ""
            except Exception:
                stderr = ""
            code = proc.wait()

            if self._abort:
                self.finished.emit(False, "已取消", self.output)
                return
            if code == 0 and Path(self.output).exists():
                self.progress.emit(100)
                self.finished.emit(True, "合成完成", self.output)
                return
            if attempt == 0 and re.search(r"codec|Invalid|non -|muxing", stderr, re.I):
                continue
            message = ffmpeg_failure("ffmpeg 合成失败", code, stderr, "merge_ffmpeg_error.log", cmd)
            self.finished.emit(False, message, self.output)
            return


# ---------------------------------------------------------------------------
# 主窗口
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MC 熔炉合成器 · 视频 + 音频")
        self.resize(1260, 840)
        self.setMinimumSize(1080, 720)

        self.video_path = ""
        self.audio_path = ""
        self.duration = 0.0
        self.audio_duration = 0.0
        self.has_video_audio = True
        self.audio_segments = []
        self.playhead = 0.0
        self.worker = None
        self.custom_output = False
        self.last_output = ""
        self.audio_preview = None
        self.audio_preview_output = None
        self.preview_audio_path = ""
        self.subtitle_cues = []
        self.subtitle_ass = ""
        self.subtitle_worker = None
        self.subtitle_range_start = None
        self.video_width = 0
        self.video_height = 0
        self._undo_stack = []
        self._redo_stack = []

        self._build_ui()
        self._build_player()
        retranslate_all(QApplication.instance())

    # ---------- UI ----------

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)

        self.setStyleSheet(
            "QMainWindow, QWidget{background:#2f2f2f;color:#e8e8e8;}"
            "QFrame#panel{background:#3b3b3b;border:2px solid #151515;}"
            "QFrame#slot{background:#555555;border:2px solid #151515;}"
            "QLabel{font-family:'Microsoft YaHei';font-size:11px;}"
            "QPushButton{background:#6b6b6b;border:2px solid #151515;color:#ffffff;"
            "font-family:'Microsoft YaHei';font-size:11px;padding:6px 10px;}"
            "QPushButton:hover{background:#7d7d7d;}"
            "QPushButton:pressed{background:#565656;}"
            "QPushButton:disabled{background:#4a4a4a;color:#9a9a9a;}"
            "QLineEdit{background:#262626;border:2px solid #151515;color:#d8d8d8;"
            "font-family:Consolas;font-size:10px;padding:4px 6px;}"
        )

        title = QLabel("⛏  熔炉合成台  <span style='color:#9a9a9a;font-size:11px;'>视频在上 · 音频在下 · 合成成片</span>")
        title.setTextFormat(Qt.RichText)
        title.setStyleSheet("font-family:'Microsoft YaHei';font-size:19px;font-weight:bold;color:#ffffff;")

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(10)
        header.addWidget(title, 1)
        self.lang_btn = QPushButton("language")
        self.lang_btn.setFixedWidth(92)
        self.lang_btn.setToolTip("切换界面语言 / Switch language / Сменить язык")
        lang_menu = QMenu(self)
        self._lang_actions = []
        for code in ("zh", "ja", "en", "ru"):
            action = lang_menu.addAction(I18N.native_names[code])
            action.setCheckable(True)
            action.setChecked(code == I18N.current)
            action.setData(code)
            action.triggered.connect(lambda checked=False, value=code: self.set_language(value))
            self._lang_actions.append(action)
        self.lang_btn.setMenu(lang_menu)
        header.addWidget(self.lang_btn)
        root.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(6)

        left = QFrame()
        left.setObjectName("panel")
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(14, 12, 14, 12)
        left_lay.setSpacing(8)

        src_title = QLabel("① 原料槽")
        src_title.setStyleSheet("font-size:13px;font-weight:bold;color:#f0f0f0;")
        left_lay.addWidget(src_title)

        self.video_slot = SlotWidget("视频素材（上层）", "video", "视频文件 (*.mp4 *.mkv *.avi *.mov *.flv *.webm *.wmv *.m4v)")
        self.audio_slot = SlotWidget("音频素材（下层）", "audio", "音频文件 (*.mp3 *.wav *.m4a *.aac *.flac *.ogg)")
        self.video_slot.fileSelected.connect(self.on_video_selected)
        self.audio_slot.fileSelected.connect(self.on_audio_selected)
        left_lay.addWidget(self.video_slot)
        left_lay.addWidget(self.audio_slot)

        vol_title = QLabel("② 音量调节")
        vol_title.setStyleSheet("font-size:13px;font-weight:bold;color:#f0f0f0;margin-top:4px;")
        left_lay.addWidget(vol_title)

        self.video_vol = VolumeRow("视频原声")
        self.audio_vol = VolumeRow("新增音频")
        left_lay.addWidget(self.video_vol)
        left_lay.addWidget(self.audio_vol)

        sub_title = QLabel("③ 字幕台（独立识别 · 央视样式 · 居中白字）")
        sub_title.setStyleSheet("font-size:13px;font-weight:bold;color:#f0f0f0;margin-top:4px;")
        left_lay.addWidget(sub_title)

        sub_source_row = QHBoxLayout()
        sub_source_row.setSpacing(6)
        sub_source_row.addWidget(QLabel("识别音源"))
        self.sub_source_combo = QComboBox()
        self.sub_source_combo.addItem("视频原声（只需视频即可识别）", "video")
        self.sub_source_combo.addItem("新增音频", "audio")
        self.sub_source_combo.addItem("成品视频（最近一次合成）", "output")
        self.sub_source_combo.setToolTip(
            "可脱离合成独立使用：只放入视频即可从视频原声识别字幕"
        )
        sub_source_row.addWidget(self.sub_source_combo, 1)
        left_lay.addLayout(sub_source_row)

        sub_row = QHBoxLayout()
        sub_row.setSpacing(6)
        self.sub_burn_check = QCheckBox("烧录字幕")
        self.sub_burn_check.setChecked(True)
        self.sub_recognize_btn = QPushButton("一键识别全片")
        self.sub_range_start_btn = QPushButton("开始识别")
        self.sub_range_stop_btn = QPushButton("停止识别")
        self.sub_range_stop_btn.setEnabled(False)
        self.sub_import_btn = QPushButton("导入 SRT")
        self.sub_clear_btn = QPushButton("清除")
        sub_row.addWidget(self.sub_burn_check)
        sub_row.addWidget(self.sub_recognize_btn)
        sub_row.addWidget(self.sub_range_start_btn)
        sub_row.addWidget(self.sub_range_stop_btn)
        sub_row.addWidget(self.sub_import_btn)
        sub_row.addWidget(self.sub_clear_btn)
        left_lay.addLayout(sub_row)

        self.sub_range_hint = QLabel("区间识别：移动播放头到起点点“开始识别”，到终点点“停止识别”（结果追加到字幕轨）｜双击字幕文字可直接修改")
        self.sub_range_hint.setStyleSheet("color:#8a8a8a;font-size:10px;")
        left_lay.addWidget(self.sub_range_hint)

        self.subtitle_list = QListWidget()
        self.subtitle_list.setFixedHeight(58)
        self.subtitle_list.setStyleSheet(
            "QListWidget{background:#262626;border:2px solid #151515;color:#d8d8d8;"
            "font-family:'Microsoft YaHei';font-size:10px;}"
        )
        self.subtitle_list.setToolTip("双击字幕文字可直接修改；时间不变，修改后自动更新字幕轨和成品")
        self.subtitle_list.itemDoubleClicked.connect(self.edit_subtitle_item)
        self.subtitle_list.itemChanged.connect(self.on_subtitle_item_changed)
        placeholder = QListWidgetItem("尚未识别字幕")
        placeholder.setFlags(placeholder.flags() & ~Qt.ItemIsEditable)
        self.subtitle_list.addItem(placeholder)
        left_lay.addWidget(self.subtitle_list)

        out_title = QLabel("④ 成品路径（自动按版本命名，原视频保留）")
        out_title.setStyleSheet("font-size:13px;font-weight:bold;color:#f0f0f0;margin-top:4px;")
        left_lay.addWidget(out_title)

        out_row = QHBoxLayout()
        out_row.setSpacing(6)
        self.output_edit = QLineEdit()
        self.output_edit.setReadOnly(True)
        self.output_edit.setPlaceholderText("选择视频后自动生成")
        out_btn = QPushButton("更改")
        out_btn.setFixedWidth(58)
        out_btn.clicked.connect(self.choose_output)
        out_row.addWidget(self.output_edit, 1)
        out_row.addWidget(out_btn)
        left_lay.addLayout(out_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.start_btn = QPushButton("▶  开始合成")
        self.start_btn.setFixedHeight(38)
        self.start_btn.setStyleSheet(
            "QPushButton{background:#5fa85f;border:2px solid #151515;color:#ffffff;"
            "font-family:'Microsoft YaHei';font-size:13px;font-weight:bold;}"
            "QPushButton:hover{background:#6fc06f;}"
            "QPushButton:pressed{background:#4d8c4d;}"
            "QPushButton:disabled{background:#4c6b4c;color:#b4c4b4;}"
        )
        self.start_btn.clicked.connect(self.start_merge)
        self.open_btn = QPushButton("打开成品")
        self.open_btn.setFixedHeight(38)
        self.open_btn.setEnabled(False)
        self.open_btn.clicked.connect(self.open_output)
        btn_row.addWidget(self.start_btn, 2)
        btn_row.addWidget(self.open_btn, 1)
        left_lay.addLayout(btn_row)

        project_row = QHBoxLayout()
        project_row.setSpacing(6)
        self.save_project_btn = QPushButton("保存工程")
        self.load_project_btn = QPushButton("打开工程")
        project_row.addWidget(self.save_project_btn)
        project_row.addWidget(self.load_project_btn)
        left_lay.addLayout(project_row)

        self.left_status = QLabel("等待放入原料…")
        self.left_status.setStyleSheet("color:#9a9a9a;")
        left_lay.addWidget(self.left_status)

        body.addWidget(left, 3)

        self.arrow = FurnaceArrow()
        arrow_wrap = QVBoxLayout()
        arrow_wrap.setContentsMargins(0, 0, 0, 0)
        arrow_wrap.addStretch(1)
        arrow_wrap.addWidget(self.arrow, 0, Qt.AlignCenter)
        arrow_wrap.addStretch(1)
        arrow_holder = QWidget()
        arrow_holder.setLayout(arrow_wrap)
        body.addWidget(arrow_holder, 0)

        right = QFrame()
        right.setObjectName("panel")
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(14, 12, 14, 12)
        right_lay.setSpacing(8)

        out_label = QLabel("④ 成品预览")
        out_label.setStyleSheet("font-size:13px;font-weight:bold;color:#f0f0f0;")
        right_lay.addWidget(out_label)

        self.player_stack = QStackedWidget()
        self.player_stack.setStyleSheet("background:#151515;border:2px solid #111111;")

        placeholder = QWidget()
        ph_lay = QVBoxLayout(placeholder)
        ph_lay.setAlignment(Qt.AlignCenter)
        ph_icon = QLabel("▣")
        ph_icon.setAlignment(Qt.AlignCenter)
        ph_icon.setStyleSheet("font-size:54px;color:#4b4b4b;")
        ph_text = QLabel("合成完成后，成品视频会在这里播放")
        ph_text.setAlignment(Qt.AlignCenter)
        ph_text.setStyleSheet("color:#777777;font-size:12px;")
        ph_lay.addWidget(ph_icon)
        ph_lay.addWidget(ph_text)
        self.player_stack.addWidget(placeholder)

        self.video_holder = QWidget()
        self.video_holder_lay = QVBoxLayout(self.video_holder)
        self.video_holder_lay.setContentsMargins(0, 0, 0, 0)
        self.player_stack.addWidget(self.video_holder)
        self.player_stack.setCurrentIndex(0)
        right_lay.addWidget(self.player_stack, 1)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(6)
        self.play_btn = QPushButton("▶ 播放")
        self.play_btn.setFixedWidth(74)
        self.stop_btn = QPushButton("■")
        self.stop_btn.setFixedWidth(34)
        self.play_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.open_btn2 = QPushButton("在文件夹中显示")
        self.open_btn2.setEnabled(False)
        self.open_btn2.clicked.connect(self.show_in_folder)
        ctrl_row.addWidget(self.play_btn)
        ctrl_row.addWidget(self.stop_btn)
        ctrl_row.addWidget(self.open_btn2, 1)
        right_lay.addLayout(ctrl_row)

        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 1000)
        self.seek_slider.setEnabled(False)
        right_lay.addWidget(self.seek_slider)

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setStyleSheet("color:#bdbdbd;font-family:Consolas;")
        right_lay.addWidget(self.time_label)

        self.timeline = TimelineWidget()
        right_lay.addWidget(self.timeline)

        track_row = QHBoxLayout()
        track_row.setSpacing(6)
        self.split_btn = QPushButton("切分")
        self.delete_seg_btn = QPushButton("删除片段")
        self.duplicate_btn = QPushButton("复制片段")
        self.play_from_btn = QPushButton("从此刻播放")
        self.split_btn.setEnabled(False)
        self.delete_seg_btn.setEnabled(False)
        self.duplicate_btn.setEnabled(False)
        self.play_from_btn.setEnabled(False)
        track_row.addWidget(self.split_btn)
        track_row.addWidget(self.delete_seg_btn)
        track_row.addWidget(self.duplicate_btn)
        track_row.addWidget(self.play_from_btn, 1)
        right_lay.addLayout(track_row)

        edit_row = QHBoxLayout()
        edit_row.setSpacing(6)
        self.undo_btn = QPushButton("↶ 撤销")
        self.redo_btn = QPushButton("↷ 重做")
        self.reset_track_btn = QPushButton("还原轨道")
        self.undo_btn.setEnabled(False)
        self.redo_btn.setEnabled(False)
        self.reset_track_btn.setEnabled(False)
        edit_row.addWidget(self.undo_btn)
        edit_row.addWidget(self.redo_btn)
        edit_row.addWidget(self.reset_track_btn, 1)
        right_lay.addLayout(edit_row)

        hint = QLabel("提示：拖动片段移动 · 拖两端裁剪 · 右键删除/切分/复制 · 双击轨道播放")
        hint.setStyleSheet("color:#8a8a8a;font-size:10px;")
        right_lay.addWidget(hint)

        self.status_label = QLabel("状态：空闲")
        self.status_label.setStyleSheet(
            "background:#262626;border:2px solid #151515;padding:7px;color:#d7d7d7;"
        )
        right_lay.addWidget(self.status_label)

        body.addWidget(right, 4)
        root.addLayout(body, 1)

    def set_language(self, code: str):
        """切换界面语言，保存偏好并即时刷新所有已创建的控件。"""
        if code not in I18N.translations:
            return
        I18N.set(code)
        save_language_setting(code)
        retranslate_all(QApplication.instance())
        for action in getattr(self, "_lang_actions", []):
            action.setChecked(action.data() == code)
        if self.last_output:
            self.sub_source_combo.setItemText(2, f"成品视频 · {Path(self.last_output).name}")

    def _build_player(self):
        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.video_widget = QVideoWidget(self.video_holder)
        self.video_holder_lay.addWidget(self.video_widget)
        self.player.setVideoOutput(self.video_widget)

        self.audio_preview = QMediaPlayer(self)
        self.audio_preview_output = QAudioOutput(self)
        self.audio_preview.setAudioOutput(self.audio_preview_output)
        self.audio_preview.positionChanged.connect(self.on_audio_preview_position)
        self.audio_preview.playbackStateChanged.connect(self.on_audio_preview_state)

        self.play_btn.clicked.connect(self.toggle_play)
        self.stop_btn.clicked.connect(self.stop_play)
        self.seek_slider.sliderMoved.connect(self.seek_to)
        self.player.positionChanged.connect(self.on_position_changed)
        self.player.durationChanged.connect(self.on_duration_changed)
        self.player.playbackStateChanged.connect(self.on_playback_state)
        self.player.errorOccurred.connect(lambda *_: self.status_label.setText("状态：预览播放出错（不影响已导出的文件）"))
        self.timeline.seekRequested.connect(self.on_timeline_seek)
        self.timeline.playRequested.connect(self.play_audio_from_playhead)
        self.timeline.segmentsChanged.connect(self.on_segments_changed)
        self.timeline.actionRequested.connect(self.on_timeline_action)
        self.timeline.editStarted.connect(self.push_undo)
        self.split_btn.clicked.connect(self.split_music)
        self.delete_seg_btn.clicked.connect(self.delete_selected_segment)
        self.duplicate_btn.clicked.connect(self.duplicate_selected_segment)
        self.undo_btn.clicked.connect(self.undo_segments)
        self.redo_btn.clicked.connect(self.redo_segments)
        self.reset_track_btn.clicked.connect(self.reset_audio_track)
        self.play_from_btn.clicked.connect(self.play_audio_from_playhead)
        self.sub_recognize_btn.clicked.connect(self.recognize_subtitles)
        self.sub_range_start_btn.clicked.connect(self.mark_subtitle_start)
        self.sub_range_stop_btn.clicked.connect(self.recognize_subtitle_range)
        self.sub_import_btn.clicked.connect(self.import_srt)
        self.sub_clear_btn.clicked.connect(self.clear_subtitles)
        self.save_project_btn.clicked.connect(self.save_project)
        self.load_project_btn.clicked.connect(self.load_project)

    # ---------- 槽函数 ----------

    def on_video_selected(self, path: str):
        self.video_path = path
        self.custom_output = False
        self.duration, self.has_video_audio = probe_media(path)
        self.video_width, self.video_height = probe_video_size(path)
        if self.subtitle_cues:
            self.rebuild_subtitle_ass()
        self.video_vol.set_enabled(
            self.has_video_audio,
            "该视频没有音轨，视频原声调节不可用",
        )
        self.video_slot.hint_label.setText(
            f"时长 {fmt_time(self.duration * 1000)} · " + ("含原声" if self.has_video_audio else "无原声")
        )
        self.output_edit.setText(next_version_path(path))
        self.timeline.set_durations(self.duration, self.audio_duration)
        self.left_status.setText("原料已就位，原视频不会被改动")
        self.status_label.setText("状态：就绪")
        self.sub_recognize_btn.setEnabled(True)
        self.sub_range_start_btn.setEnabled(True)
        if self.subtitle_range_start is not None:
            self.subtitle_range_start = None
            self.sub_range_stop_btn.setEnabled(False)
            self.sub_range_hint.setText(
                "区间识别：移动播放头到起点点“开始识别”，到终点点“停止识别”（结果追加到字幕轨）"
            )

    def on_audio_selected(self, path: str):
        self.audio_path = path
        self.audio_duration, _ = probe_media(path)
        self.audio_segments = [{
            "source_start": 0.0,
            "duration": max(self.audio_duration, 0.1),
            "timeline_start": 0.0,
        }]
        self._undo_stack = []
        self._redo_stack = []
        self.timeline.set_durations(self.duration, self.audio_duration)
        self.timeline.set_segments(self.audio_segments)
        wave_duration, peaks = compute_waveform(path)
        self.timeline.set_waveform(peaks, wave_duration or self.audio_duration)
        self.split_btn.setEnabled(True)
        self.delete_seg_btn.setEnabled(True)
        self.duplicate_btn.setEnabled(True)
        self.reset_track_btn.setEnabled(True)
        self.play_from_btn.setEnabled(True)
        self.audio_slot.hint_label.setText(
            f"时长 {fmt_time(self.audio_duration * 1000)} · 波形已载入"
        )
        self.left_status.setText("原料已就位，可以开始合成")
        self.status_label.setText("状态：就绪，可拖动轨道或切分音乐")

    def choose_output(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "保存成品", self.output_edit.text() or "成品.mp4", "MP4 视频 (*.mp4)"
        )
        if path:
            if not path.lower().endswith(".mp4"):
                path += ".mp4"
            self.output_edit.setText(path)
            self.custom_output = True

    def start_merge(self):
        if self.worker is not None and self.worker.isRunning():
            return
        if not self.video_path or not Path(self.video_path).exists():
            QMessageBox.warning(self, "缺少原料", "请先选择视频文件")
            return
        if not self.audio_path or not Path(self.audio_path).exists():
            QMessageBox.warning(self, "缺少原料", "请先选择音频文件")
            return
        if not self.custom_output:
            self.output_edit.setText(next_version_path(self.video_path))
        output = self.output_edit.text().strip()
        if not output:
            QMessageBox.warning(self, "缺少输出路径", "请设置成品保存路径")
            return
        if Path(output).resolve() == Path(self.video_path).resolve():
            QMessageBox.warning(self, "不能覆盖原视频", "成品路径不能与原视频相同，原视频会被保留")
            return
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        self.last_output = output

        # 先停掉预览，避免播放器占用目标文件或临时预览文件
        if self.player.playbackState() != QMediaPlayer.StoppedState:
            self.player.stop()
        if self.audio_preview.playbackState() != QMediaPlayer.StoppedState:
            self.audio_preview.stop()

        # 先写同目录临时成片，成功后原子替换；避免 ffmpeg 直接覆盖被占用的文件
        staging = Path(output).parent / f".{Path(output).stem}.vfurnace-{uuid.uuid4().hex}.mp4"
        self._merge_final_output = output
        self._merge_staging_output = str(staging)

        if not self.audio_segments:
            self.audio_segments = [{
                "source_start": 0.0,
                "duration": max(self.audio_duration, 0.1),
                "timeline_start": 0.0,
            }]
        sub_path = ""
        if self.sub_burn_check.isChecked() and self.subtitle_ass and Path(self.subtitle_ass).exists():
            sub_path = self.subtitle_ass
        self.worker = MergeWorker(
            self.video_path,
            self.audio_path,
            self._merge_staging_output,
            self.video_vol.value(),
            self.audio_vol.value(),
            self.has_video_audio,
            self.duration,
            self.audio_segments,
            sub_path,
        )
        self.worker.progress.connect(self.on_merge_progress)
        self.worker.finished.connect(self.on_merge_finished)
        self.start_btn.setEnabled(False)
        self.start_btn.setText("⏳ 合成中…")
        self.arrow.set_active(True)
        self.arrow.set_progress(0.0)
        self.status_label.setText("状态：熔炉点火中…")
        self.worker.start()

    def on_merge_progress(self, value: int):
        self.arrow.set_progress(value / 100.0)
        self.status_label.setText(f"状态：正在合成… {value}%")

    def on_merge_finished(self, ok: bool, message: str, output: str):
        self.arrow.set_active(False)
        self.start_btn.setEnabled(True)
        self.start_btn.setText("▶  开始合成")

        produced = output
        final = getattr(self, "_merge_final_output", output)
        if ok:
            try:
                if Path(produced).resolve() != Path(final).resolve():
                    Path(produced).replace(final)
            except Exception as exc:
                ok = False
                message = f"成品写入失败：{exc}"

        if not ok:
            self.arrow.set_progress(0.0)
            self.status_label.setText(f"状态：{message}")
            if message != "已取消":
                QMessageBox.warning(self, "合成失败", message)
            try:
                if produced and produced != final and Path(produced).exists():
                    Path(produced).unlink(missing_ok=True)
            except Exception:
                pass
            return

        output = final
        self.arrow.set_progress(1.0)
        self.status_label.setText(f"状态：{message}（原视频已保留）→ {output}")
        if not self.custom_output:
            self.output_edit.setText(next_version_path(self.video_path))
        self.open_btn.setEnabled(True)
        self.open_btn2.setEnabled(True)
        self.player.setSource(QUrl.fromLocalFile(output))
        self.sub_source_combo.setItemText(2, f"成品视频 · {Path(output).name}")
        self.player_stack.setCurrentIndex(1)
        self.play_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)
        self.seek_slider.setEnabled(True)
        # 加载第一帧作为静态预览，然后停在开头
        self.player.play()
        QTimer.singleShot(900, self.player.pause)
        QTimer.singleShot(950, lambda: self.seek_slider.setValue(0))

    def open_output(self):
        path = self.last_output or self.output_edit.text()
        if Path(path).exists():
            os.startfile(path)  # noqa: S606

    def show_in_folder(self):
        path = self.last_output or self.output_edit.text()
        if Path(path).exists():
            os.startfile(str(Path(path).parent))  # noqa: S606

    def stop_audio_preview(self):
        """停止独立的音频预览播放器，避免切分/裁剪后旧编排继续发声。"""
        if self.audio_preview is not None and self.audio_preview.playbackState() != QMediaPlayer.StoppedState:
            self.audio_preview.stop()

    def toggle_play(self):
        self.stop_audio_preview()
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def stop_play(self):
        self.stop_audio_preview()
        self.player.stop()
        self.seek_slider.setValue(0)

    def seek_to(self, value: int):
        self.stop_audio_preview()
        if self.player.duration() > 0:
            self.player.setPosition(int(self.player.duration() * value / 1000))

    def on_position_changed(self, pos: int):
        duration = self.player.duration()
        if duration > 0:
            self.seek_slider.blockSignals(True)
            self.seek_slider.setValue(int(pos / duration * 1000))
            self.seek_slider.blockSignals(False)
        self.playhead = pos / 1000.0
        self.timeline.set_playhead(self.playhead)
        self.time_label.setText(f"{fmt_time(pos)} / {fmt_time(duration)}")

    def on_duration_changed(self, duration: int):
        self.time_label.setText(f"00:00 / {fmt_time(duration)}")

    def on_playback_state(self, state):
        if state == QMediaPlayer.PlayingState:
            self.stop_audio_preview()
        self.play_btn.setText("⏸ 暂停" if state == QMediaPlayer.PlayingState else "▶ 播放")

    def on_audio_preview_position(self, pos: int):
        """音频预览播放时驱动时间线播放头，与声音保持同步。"""
        if self.audio_preview is None or self.audio_preview.playbackState() != QMediaPlayer.PlayingState:
            return
        self.playhead = pos / 1000.0
        self.timeline.set_playhead(self.playhead)
        duration = self.audio_preview.duration()
        self.time_label.setText(
            f"{fmt_time(pos)} / {fmt_time(duration if duration > 0 else self.duration * 1000)}"
        )

    def on_audio_preview_state(self, state):
        """音频预览停止/播完时复位播放按钮，避免按钮卡在暂停。"""
        if state == QMediaPlayer.PlayingState:
            # 与视频播放器互斥：音频预览播放时停掉视频
            if self.player.playbackState() == QMediaPlayer.PlayingState:
                self.player.pause()
            self.play_btn.setText("⏸ 暂停")
        elif state == QMediaPlayer.StoppedState:
            self.play_btn.setText("▶ 播放")

    # ---------- 轨道编辑 ----------

    def push_undo(self):
        self._undo_stack.append(copy.deepcopy(self.audio_segments))
        if len(self._undo_stack) > 40:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
        self.update_edit_buttons()

    def update_edit_buttons(self):
        self.undo_btn.setEnabled(bool(self._undo_stack))
        self.redo_btn.setEnabled(bool(self._redo_stack))
        has_sel = 0 <= self.timeline.selected < len(self.audio_segments)
        self.delete_seg_btn.setEnabled(has_sel)
        self.duplicate_btn.setEnabled(has_sel)
        self.split_btn.setEnabled(bool(self.audio_segments))

    def undo_segments(self):
        if not self._undo_stack:
            return
        self._redo_stack.append(copy.deepcopy(self.audio_segments))
        self.audio_segments = self._undo_stack.pop()
        self.apply_segments("已撤销")

    def redo_segments(self):
        if not self._redo_stack:
            return
        self._undo_stack.append(copy.deepcopy(self.audio_segments))
        self.audio_segments = self._redo_stack.pop()
        self.apply_segments("已重做")

    def apply_segments(self, message: str):
        self.stop_audio_preview()
        self.timeline.set_segments(self.audio_segments)
        self.update_edit_buttons()
        self.status_label.setText(
            f"状态：{message}，音频轨 {len(self.audio_segments)} 段"
        )

    def on_timeline_action(self, action: str, index: int, t: float):
        if action == "select":
            self.update_edit_buttons()
        elif action == "split":
            self.split_music(index, t)
        elif action == "delete":
            self.delete_segment(index)
        elif action == "duplicate":
            self.duplicate_segment(index)
        elif action == "play":
            self.playhead = max(0.0, t)
            self.timeline.set_playhead(self.playhead)
            self.play_audio_from_playhead()

    def delete_segment(self, index: int = -1):
        if index < 0:
            index = self.timeline.selected
        if not (0 <= index < len(self.audio_segments)):
            return
        self.push_undo()
        removed = self.audio_segments.pop(index)
        self.timeline.selected = -1
        self.apply_segments(f"已删除片段 {index + 1}（{removed['duration']:.1f} 秒）")

    def delete_selected_segment(self):
        self.delete_segment()

    def duplicate_segment(self, index: int = -1):
        if index < 0:
            index = self.timeline.selected
        if not (0 <= index < len(self.audio_segments)):
            return
        self.push_undo()
        seg = dict(self.audio_segments[index])
        seg["timeline_start"] = round(
            seg["timeline_start"] + seg["duration"], 3
        )
        self.audio_segments.insert(index + 1, seg)
        self.timeline.selected = index + 1
        self.apply_segments("已复制片段到右侧")

    def duplicate_selected_segment(self):
        self.duplicate_segment()

    def on_timeline_seek(self, seconds: float):
        self.stop_audio_preview()
        self.playhead = max(0.0, seconds)
        self.timeline.set_playhead(self.playhead)
        if not self.player.source().isEmpty() and self.player.duration() > 0:
            self.player.setPosition(int(self.playhead * 1000))
        else:
            self.time_label.setText(f"{fmt_time(self.playhead * 1000)} / {fmt_time(self.duration * 1000)}")

    def on_segments_changed(self):
        # 拖动裁剪把手改变片段后，旧的编排预览已失效，立即停声
        self.stop_audio_preview()
        if self.audio_segments:
            self.update_edit_buttons()
            self.status_label.setText(f"状态：音频轨已编排为 {len(self.audio_segments)} 段")

    def split_music(self, index: int = -1, t: float = None):
        if not self.audio_segments:
            return
        if t is None:
            t = self.playhead
        candidates = ([index] if 0 <= index < len(self.audio_segments)
                      else list(range(len(self.audio_segments))))
        for i in candidates:
            seg = self.audio_segments[i]
            start = seg["timeline_start"]
            end = start + seg["duration"]
            if start + 0.15 < t < end - 0.15:
                left_len = t - start
                left = {
                    "source_start": seg["source_start"],
                    "duration": left_len,
                    "timeline_start": start,
                }
                right = {
                    "source_start": seg["source_start"] + left_len,
                    "duration": seg["duration"] - left_len,
                    "timeline_start": t,
                }
                self.push_undo()
                self.audio_segments[i:i + 1] = [left, right]
                self.timeline.selected = i + 1
                self.apply_segments("音乐已切分")
                return
        QMessageBox.information(self, "无法切分", "请把播放头拖到音频片段内部，或右键片段选择“在此处切分”。")

    def reset_audio_track(self):
        if not self.audio_path:
            return
        self.push_undo()
        self.audio_segments = [{
            "source_start": 0.0,
            "duration": max(self.audio_duration, 0.1),
            "timeline_start": 0.0,
        }]
        self.timeline.selected = -1
        self.apply_segments("音频轨已还原为完整音乐")

    def render_preview_audio(self) -> str:
        """按当前片段编排渲染一份临时音频，供“从此刻播放”使用。"""
        if not self.audio_path:
            return ""
        if self.audio_preview.playbackState() != QMediaPlayer.StoppedState:
            self.audio_preview.stop()
        temp_dir = runtime_temp_dir()
        old_preview = getattr(self, "preview_audio_path", "")
        if old_preview:
            try:
                Path(old_preview).unlink(missing_ok=True)
            except Exception:
                pass
        target = temp_dir / f"arranged_preview_{uuid.uuid4().hex}.m4a"
        self.preview_audio_path = str(target)
        segments = self.audio_segments or [{
            "source_start": 0.0,
            "duration": max(self.audio_duration, 0.1),
            "timeline_start": 0.0,
        }]
        filt, out_label = arranged_audio_filter(
            segments, self.audio_vol.value(), audio_pad="0:a", video_pad=None, pad=False
        )
        # 预览时长取音频片段实际的最晚结束位置，视频仅作为下限之一，
        # 这样把音频切短后预览不会再用整段视频时长把声音拖长
        audio_end = max((s["timeline_start"] + s["duration"] for s in segments), default=0.0)
        total = max(audio_end, 0.5)
        cmd = [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", self.audio_path, "-filter_complex", filt,
            "-map", out_label, "-t", f"{total:.3f}",
            "-c:a", "aac", "-b:a", "160k", str(target),
        ]
        try:
            result = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="ignore",
                creationflags=NO_WINDOW, timeout=120,
            )
        except Exception as exc:
            QMessageBox.warning(self, "预览失败", f"无法生成编排预览：{exc}")
            return ""
        if result.returncode != 0 or not target.exists():
            message = ffmpeg_failure(
                "音频编排预览生成失败", result.returncode, result.stderr,
                "preview_ffmpeg_error.log", cmd,
            )
            QMessageBox.warning(self, "预览失败", message)
            return ""
        return str(target)

    def play_audio_from_playhead(self):
        if not self.audio_path:
            QMessageBox.warning(self, "缺少音频", "请先选择音频文件")
            return
        # 与视频播放器互斥：音频预览播放前彻底停掉视频，避免画面停住却仍有残留声音
        if self.player.playbackState() != QMediaPlayer.StoppedState:
            self.player.stop()
        # 每次都按最新片段重新渲染，确保切分/裁剪后的编排立即生效
        path = self.render_preview_audio()
        if not path:
            return
        source = QUrl.fromLocalFile(path)
        self.audio_preview.setSource(source)
        t = max(0.0, min(self.playhead, self.audio_duration))
        self.audio_preview.setPosition(int(t * 1000))
        self.audio_preview.play()
        self.status_label.setText(f"状态：从 {t:.1f} 秒开始播放音频")

    # ---------- 字幕 ----------

    def subtitle_target(self) -> str:
        base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
        temp_dir = base / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        return str(temp_dir / "cctv_subtitles.ass")

    def rebuild_subtitle_ass(self):
        if not self.subtitle_cues:
            self.subtitle_ass = ""
            return
        self.subtitle_ass = write_cctv_ass(
            self.subtitle_cues, self.subtitle_target(),
            self.video_width, self.video_height,
        )

    @staticmethod
    def subtitle_display(cue) -> str:
        """字幕列表显示文本：保留完整文字，双击后可整段编辑。"""
        return f"{ass_time(cue['start'])} → {ass_time(cue['end'])}  {cue.get('text', '')}"

    def edit_subtitle_item(self, item):
        """双击字幕条目进入行内编辑，只改文字，时间由显示文本保留。"""
        row = self.subtitle_list.row(item)
        if row < 0 or row >= len(self.subtitle_cues):
            return
        self.subtitle_list.editItem(item)
        editor = self.subtitle_list.findChild(QLineEdit)
        if editor is not None:
            editor.setFocus()
            editor.selectAll()

    def on_subtitle_item_changed(self, item):
        """行内编辑提交后，把新文字写回字幕数据并同步时间线与 ASS。"""
        if self.subtitle_list.signalsBlocked():
            return
        row = self.subtitle_list.row(item)
        if row < 0 or row >= len(self.subtitle_cues):
            return

        cue = self.subtitle_cues[row]
        prefix = f"{ass_time(cue['start'])} → {ass_time(cue['end'])}  "
        raw = item.text()
        if raw.startswith(prefix):
            new_text = raw[len(prefix):]
        else:
            matched = re.match(
                r"^\s*\d+:\d{2}:\d{2}\.\d{2}\s*→\s*\d+:\d{2}:\d{2}\.\d{2}\s{2}(.*)$",
                raw,
            )
            new_text = matched.group(1) if matched else raw
        new_text = new_text.strip()

        if not new_text:
            self.subtitle_list.blockSignals(True)
            item.setText(self.subtitle_display(cue))
            self.subtitle_list.blockSignals(False)
            self.status_label.setText("状态：字幕文字不能为空，已恢复原文")
            return

        cue["text"] = new_text
        self.subtitle_list.blockSignals(True)
        item.setText(self.subtitle_display(cue))
        self.subtitle_list.blockSignals(False)
        self.timeline.set_subtitle_cues(self.subtitle_cues)
        self.rebuild_subtitle_ass()
        self.status_label.setText(f"状态：已修改第 {row + 1} 条字幕文字")

    def apply_subtitle_cues(self, cues, message: str, append: bool = False):
        new_cues = list(cues or [])
        if append and self.subtitle_cues:
            merged = list(self.subtitle_cues) + new_cues
            merged.sort(key=lambda c: c.get("start", 0.0))
            self.subtitle_cues = merged
        else:
            self.subtitle_cues = new_cues

        self.subtitle_list.blockSignals(True)
        self.subtitle_list.clear()
        for cue in self.subtitle_cues:
            item = QListWidgetItem(self.subtitle_display(cue))
            item.setFlags(item.flags() | Qt.ItemIsEditable)
            item.setToolTip("双击修改文字，时间保持不变")
            self.subtitle_list.addItem(item)
        self.subtitle_list.blockSignals(False)

        self.timeline.set_subtitle_cues(self.subtitle_cues)
        self.rebuild_subtitle_ass()
        self.sub_burn_check.setEnabled(bool(self.subtitle_cues))
        self.status_label.setText(f"状态：{message}")

    def subtitle_source(self):
        """返回 (路径, 时长, 名称)；字幕识别独立于音频槽。"""
        kind = self.sub_source_combo.currentData()
        if kind == "audio":
            path, duration, name = self.audio_path, self.audio_duration, "新增音频"
        elif kind == "output":
            path = self.last_output or self.output_edit.text()
            if not path or not Path(path).exists():
                return None, 0, "成品视频"
            duration, _ = probe_media(path)
            name = "成品视频"
        else:
            path, duration, name = self.video_path, self.duration, "视频原声"
        if not path or not Path(path).exists():
            return None, 0, name
        return path, duration, name

    def _busy_subtitle(self, busy: bool):
        self.sub_recognize_btn.setEnabled(not busy)
        self.sub_recognize_btn.setText("识别中…" if busy else "一键识别全片")
        self.sub_range_start_btn.setEnabled(not busy)
        self.sub_range_stop_btn.setEnabled(not busy and self.subtitle_range_start is not None)
        if busy:
            self.status_label.setText("状态：正在离线识别语音并生成字幕…")

    def recognize_subtitles(self):
        """一键识别整个音源（全片），结果替换当前字幕轨。"""
        if self.subtitle_worker is not None and self.subtitle_worker.isRunning():
            return
        path, duration, name = self.subtitle_source()
        if not path:
            QMessageBox.warning(
                self, "缺少素材",
                "当前音源不可用。可只放入视频，然后选择“视频原声”即可独立识别字幕。",
            )
            return
        self._busy_subtitle(True)
        self.subtitle_range_start = None
        self.sub_range_stop_btn.setEnabled(False)
        self.sub_range_hint.setText("正在识别全片…")
        self.subtitle_worker = SubtitleWorker(path, "auto", 0.0, duration or None)
        self.subtitle_worker.progress.connect(
            lambda v: self.status_label.setText(f"状态：字幕识别中… {v}%")
        )
        self.subtitle_worker.finished.connect(
            lambda ok, msg, cues: self.on_subtitle_finished(ok, msg, cues, False)
        )
        self.subtitle_worker.start()

    def mark_subtitle_start(self):
        if self.subtitle_worker is not None and self.subtitle_worker.isRunning():
            return
        path, duration, name = self.subtitle_source()
        if not path:
            QMessageBox.warning(self, "缺少素材", "请先选择可识别的素材（视频即可）")
            return
        self.subtitle_range_start = round(self.playhead, 2)
        self.sub_range_stop_btn.setEnabled(True)
        self.sub_range_hint.setText(
            f"区间起点 {fmt_time(self.subtitle_range_start * 1000)} · "
            f"移动播放头到终点后点“停止识别”"
        )
        self.status_label.setText(
            f"状态：已标记识别起点 {self.subtitle_range_start:.1f} 秒"
        )

    def recognize_subtitle_range(self):
        if self.subtitle_worker is not None and self.subtitle_worker.isRunning():
            return
        if self.subtitle_range_start is None:
            return
        path, duration, name = self.subtitle_source()
        if not path:
            QMessageBox.warning(self, "缺少素材", "当前音源不可用，无法识别区间")
            return
        start = self.subtitle_range_start
        end = round(max(self.playhead, start + 0.5), 2)
        if duration and end > duration:
            end = round(duration, 2)
        if end <= start:
            QMessageBox.warning(self, "区间无效", "终点需在起点之后，请先移动播放头")
            return
        self._busy_subtitle(True)
        self.sub_range_hint.setText(
            f"正在识别 {fmt_time(start * 1000)} → {fmt_time(end * 1000)}…"
        )
        self.subtitle_worker = SubtitleWorker(path, "auto", start, end)
        self.subtitle_worker.progress.connect(
            lambda v: self.status_label.setText(f"状态：区间字幕识别中… {v}%")
        )
        self.subtitle_worker.finished.connect(
            lambda ok, msg, cues: self.on_subtitle_finished(ok, msg, cues, True)
        )
        self.subtitle_worker.start()
        self.subtitle_range_start = None

    def on_subtitle_finished(self, ok: bool, message: str, cues: list, append: bool = False):
        self._busy_subtitle(False)
        self.sub_range_hint.setText(
            "区间识别：移动播放头到起点点“开始识别”，到终点点“停止识别”（结果追加到字幕轨）"
        )
        if ok:
            self.apply_subtitle_cues(cues, message, append=append)
        else:
            self.status_label.setText(f"状态：{message}")

    def import_srt(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "导入字幕", "", "字幕文件 (*.srt *.txt)"
        )
        if not path:
            return
        try:
            text = Path(path).read_text(encoding="utf-8-sig", errors="ignore")
        except Exception as exc:
            QMessageBox.warning(self, "读取失败", str(exc))
            return
        cues = []
        for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if not lines:
                continue
            idx = 1 if lines[0].isdigit() else 0
            if idx >= len(lines) or "-->" not in lines[idx]:
                continue

            def parse_t(value: str) -> float:
                value = value.strip().replace(",", ".")
                parts = value.split(":")
                try:
                    if len(parts) == 3:
                        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
                    if len(parts) == 2:
                        return int(parts[0]) * 60 + float(parts[1])
                except ValueError:
                    pass
                return 0.0

            a, b = lines[idx].split("-->", 1)
            body = " ".join(lines[idx + 1:])
            if body:
                cues.append({"start": parse_t(a), "end": parse_t(b), "text": body})
        if not cues:
            QMessageBox.warning(self, "导入失败", "没有在文件中找到有效的 SRT 字幕")
            return
        self.apply_subtitle_cues(cues, f"已导入 {len(cues)} 条字幕")

    def clear_subtitles(self):
        self.subtitle_cues = []
        self.subtitle_ass = ""
        self.subtitle_list.clear()
        placeholder = QListWidgetItem("尚未识别字幕")
        placeholder.setFlags(placeholder.flags() & ~Qt.ItemIsEditable)
        self.subtitle_list.addItem(placeholder)
        self.timeline.set_subtitle_cues([])
        self.status_label.setText("状态：字幕已清除")

    # ---------- 工程文件（本地实现，云服务未开通时可用） ----------

    def save_project(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "保存工程", "熔炉工程.json", "工程文件 (*.json)"
        )
        if not path:
            return
        data = {
            "version": 1,
            "video": self.video_path,
            "audio": self.audio_path,
            "output": self.output_edit.text(),
            "custom_output": self.custom_output,
            "video_volume": self.video_vol.value(),
            "audio_volume": self.audio_vol.value(),
            "segments": self.audio_segments,
            "subtitles": self.subtitle_cues,
            "playhead": self.playhead,
        }
        try:
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.status_label.setText(f"状态：工程已保存到 {path}")
        except Exception as exc:
            QMessageBox.warning(self, "保存失败", str(exc))

    def load_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "打开工程", "", "工程文件 (*.json)"
        )
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception as exc:
            QMessageBox.warning(self, "打开失败", str(exc))
            return
        if data.get("video") and Path(data["video"]).exists():
            self.video_slot.set_path(data["video"])
        if data.get("audio") and Path(data["audio"]).exists():
            self.audio_slot.set_path(data["audio"])
        self.output_edit.setText(data.get("output", ""))
        self.custom_output = bool(data.get("custom_output", False))
        self.video_vol.slider.setValue(int(data.get("video_volume", 100)))
        self.audio_vol.slider.setValue(int(data.get("audio_volume", 100)))
        self.audio_segments = data.get("segments") or []
        self._undo_stack = []
        self._redo_stack = []
        self.timeline.set_segments(self.audio_segments)
        self.apply_subtitle_cues(data.get("subtitles") or [], "工程已载入")
        self.playhead = float(data.get("playhead", 0.0))
        self.timeline.set_playhead(self.playhead)
        self.update_edit_buttons()
        self.status_label.setText("状态：工程已载入")

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(3000)
        if self.subtitle_worker is not None and self.subtitle_worker.isRunning():
            self.subtitle_worker.stop()
            self.subtitle_worker.wait(3000)
        self.player.stop()
        if self.audio_preview is not None:
            self.audio_preview.stop()
        super().closeEvent(event)


def main():
    # 隐藏自检入口：MCFurnaceMerger.exe --subtitle-check <音频路径>
    if "--subtitle-check" in sys.argv:
        i = sys.argv.index("--subtitle-check")
        audio = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
        result = {"ok": False, "message": "缺少音频路径", "cues": []}
        if audio and Path(audio).exists():
            worker = SubtitleWorker(audio, "auto")
            def collect(ok, message, cues, append=False):
                result.update(ok=ok, message=message, cues=cues[:2])
            worker.finished.connect(collect)
            worker.run()
        target = Path(audio).with_name("subtitle_check.json") if audio else Path("subtitle_check.json")
        target.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return
    app = QApplication(sys.argv)
    app.setApplicationName("MCFurnaceMerger")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
