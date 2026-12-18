"""Machine-specific folders for the SignSaathi tools.

Read from Config/SignSaathiPaths.json (shared, in git), then Config/SignSaathiPaths.local.json (this PC only,
ignored by git) on top. Put your own paths in the .local file (Tools/Setup-Clone.ps1 makes one), not in the
shared file, so a pull never conflicts. Plain Python (works inside the editor and outside it).
Paths may be absolute, start with '~' (user folder), or be relative to the project folder.
    DATASET          lesson videos and SRTs (Videos/, SRT Files/, Video Links.txt)
    FFMPEG           ffmpeg.exe (falls back to ffmpeg on PATH when the configured one is missing)
    TRAINER_FBX_DIR  the trainer's word-sign FBX exports (isl_signs.import_clips)
    ROKOKO_FBX_DIR   where rokoko_take.py looks for <Take>_ue5.fbx full takes
    OUTPUT_DIR       where isl_demo_video.py copies finished videos (one folder per lesson)
"""
import json
import os
import shutil

PROJECT_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CONFIG_FILE = os.path.join(PROJECT_DIR, 'Config', 'SignSaathiPaths.json')
LOCAL_CONFIG_FILE = os.path.join(PROJECT_DIR, 'Config', 'SignSaathiPaths.local.json')

_DEFAULTS = {
    'dataset': 'D:/SignSaathi/Dataset',
    'ffmpeg': 'C:/ffmpeg/ffmpeg.exe',
    'trainer_fbx_dir': '~/Downloads/SignSaathi/Source recordings/trainer video',
    'rokoko_fbx_dir': '~/Downloads',
    'output_dir': '~/Downloads/SignSaathi',
}


def _load():
    cfg = dict(_DEFAULTS)
    for path in (CONFIG_FILE, LOCAL_CONFIG_FILE):   # the local file wins
        try:
            with open(path, encoding='utf-8') as f:
                cfg.update({k: v for k, v in json.load(f).items() if not k.startswith('_')})
        except FileNotFoundError:
            pass
    # '~' is the user folder; a relative path counts from the project folder (e.g. "Dataset").
    return {k: os.path.normpath(os.path.join(PROJECT_DIR, os.path.expanduser(v))) for k, v in cfg.items()}


_cfg = _load()
DATASET = _cfg['dataset']
TRAINER_FBX_DIR = _cfg['trainer_fbx_dir']
ROKOKO_FBX_DIR = _cfg['rokoko_fbx_dir']
OUTPUT_DIR = _cfg['output_dir']
FFMPEG = _cfg['ffmpeg'] if os.path.isfile(_cfg['ffmpeg']) else (shutil.which('ffmpeg') or _cfg['ffmpeg'])
