# -*- coding: utf-8 -*-
from modules.utils import load_json_setting, save_json_setting

def get_user_state(uid: int) -> dict:
    return load_json_setting(f"state_{uid}.json", default={})

def save_user_state(uid: int, state: dict):
    save_json_setting(f"state_{uid}.json", state)

