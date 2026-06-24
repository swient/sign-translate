#!/usr/bin/env python3
"""Sign 工具模組

提供 Sign 相關的共用函數和類別
"""

import logging
from pathlib import Path
from typing import Optional

from ament_index_python.packages import get_package_share_directory


def get_default_logger(module_name: str) -> logging.Logger:
    """取得預設日誌記錄器

    配置標準輸出流處理器與格式化器

    Args:
        module_name: 模組名稱

    Returns:
        logging.Logger: 配置好的 Logger 實例
    """
    logger = logging.getLogger(module_name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def get_model_path(config_name: str) -> Optional[Path]:
    """取得模型文件路徑

    使用 ROS 2 功能包共享路徑搜尋模型文件

    Args:
        config_name: 模型文件名稱

    Returns:
        Path: 模型文件路徑，如果找不到則回傳 None
    """
    try:
        # 取得 ROS 2 功能包共享目錄
        pkg_share_dir = get_package_share_directory("sign_vision")
        model_path = Path(pkg_share_dir) / "model" / config_name

        if model_path.exists():
            logger = get_default_logger(__name__)
            logger.info(f"找到模型文件: {model_path}")
            return model_path

        return None
    except Exception as e:
        logger = get_default_logger(__name__)
        logger.warning(f"無法取得模型文件路徑 ({config_name}): {e}")
        return None
