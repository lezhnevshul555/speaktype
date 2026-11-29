# -*- coding: utf-8 -*-
import sys
import os
import shutil
from PyInstaller.__main__ import run

if __name__ == '__main__':
    script_path = os.path.abspath(r"C:\SpeakType\src\voice_input\main.py")
    dist_path = os.path.abspath(r"C:\SpeakType\dist")
    work_path = os.path.abspath(r"C:\SpeakType\build")
    
    target_dist = os.path.join(dist_path, "SpeakType")
    if os.path.exists(target_dist):
        print(f"Removing existing {target_dist}...")
        try:
            shutil.rmtree(target_dist)
        except Exception as e:
            print(f"Warning: could not remove {target_dist}: {e}")

    opts = [
        script_path,
        '--name=SpeakType',
        '--onedir',
        '--noconsole',
        f'--distpath={dist_path}',
        f'--workpath={work_path}',
        '--clean',
        '--paths=C:/SpeakType/src/voice_input',
        '--collect-all=onnx_asr',
        '--collect-all=onnxruntime',
        '--collect-all=pystray',
        '--collect-all=PIL',
        '--collect-all=pynput',
        '--collect-all=plyer',
        '--add-data=C:/SpeakType/dictionary.json;.',
        '--add-data=C:/SpeakType/config.json;.',
        '--add-data=C:/SpeakType/model;model',
    ]
    print(f"Running PyInstaller with options: {opts}")
    run(opts)
    
    # Ensure dictionary.json and config.json are placed directly in dist\SpeakType next to SpeakType.exe
    for fname in ["dictionary.json", "config.json"]:
        src = os.path.join(r"C:\SpeakType", fname)
        dst = os.path.join(target_dist, fname)
        if os.path.exists(src):
            shutil.copy2(src, dst)
            print(f"Copied {fname} to {target_dist}")
            
    print("PyInstaller build finished.")
