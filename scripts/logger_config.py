#!/usr/bin/env python3
"""统一日志配置模块"""

import logging


def get_logger(name: str) -> logging.Logger:
    """获取统一格式的 logger
    
    Args:
        name: logger 名称，通常使用 __name__
        
    Returns:
        配置好的 Logger 实例
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s,%(msecs)03d [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    
    return logger
