from pathlib import Path

SYSTEM_FONT_FALLBACKS = [
    Path('/System/Library/Fonts/Hiragino Sans GB.ttc'),
    Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf'),
    Path('/System/Library/Fonts/PingFang.ttc'),
    Path('/System/Library/Fonts/STHeiti Medium.ttc'),
]


def font_candidates(custom_dir, role):
    custom_dir = Path(custom_dir)
    if role == 'subtitle':
        names = [
            'DeyiHei.ttf',
            '得意黑.ttf',
            'XuHeiTi.ttf',
            'ZiyuXuHeiTi.ttf',
            'ZhiYuXuHeiTi.ttf',
            '字语叙黑体.ttf',
            '叙黑体.ttf',
            'MiSansTC-Normal.ttf',
        ]
    elif role == 'label':
        names = [
            'HYShangWeiWanPiHeiW.ttf',
            'CangErFengHei.ttf',
            'HYShangWeiWanPiHei-J.ttf',
            '汉仪尚巍顽皮黑.ttf',
            '仓耳丰黑.ttf',
            'MiSansTC-Demibold.ttf',
        ]
    else:
        raise ValueError(f'unknown font role: {role}')
    return [custom_dir / name for name in names] + SYSTEM_FONT_FALLBACKS


def pick_existing_font(candidates):
    for candidate in candidates:
        candidate = Path(candidate)
        if candidate.exists():
            return candidate
    return None
