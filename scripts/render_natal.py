#!/usr/bin/env python3
"""
Natal 2026 - Pipeline de Aprimoramento e Composição Natalina
Melhora a qualidade do vídeo original, adiciona Papai Noel de trenó ao fundo
de forma harmônica, inclui efeitos de neve, estrelas, brilho lunar,
trilha de poeira mágica dourada e sinos natalinos sutis.
"""

import json
import math
import os
import random
import subprocess
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT_DIR = Path(__file__).resolve().parent.parent
INPUT_VIDEO = ROOT_DIR / "assets" / "input_video.mp4"
SANTA_ASSET = ROOT_DIR / "assets" / "santa_sleigh.png"
FELIZ_NATAL_ASSET = ROOT_DIR / "assets" / "feliz_natal.png"
OUTPUT_DIR = ROOT_DIR / "output"
WORK_DIR = ROOT_DIR / "work"
FINAL_OUTPUT = OUTPUT_DIR / "natal_2026_final.mp4"


def run_cmd(cmd):
    print(f"[CMD] {' '.join(str(c) for c in cmd)}", flush=True)
    subprocess.run(cmd, check=True)


def probe_video(path: Path):
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    out = subprocess.check_output(cmd).decode("utf-8")
    data = json.loads(out)
    v_stream = next(s for s in data["streams"] if s["codec_type"] == "video")
    a_stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    fps_parts = v_stream.get("r_frame_rate", "30/1").split("/")
    fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 else float(fps_parts[0])
    duration = float(data["format"].get("duration", v_stream.get("duration", 10.9)))
    return {
        "fps": fps,
        "duration": duration,
        "has_audio": a_stream is not None,
    }


def preprocess_video(input_path: Path, enhanced_path: Path):
    """
    Aplica redução de ruído noturno, upscale Lanczos para 1080p retrato,
    nitidez controlada e color grading cinematográfico via FFmpeg.
    """
    vf = (
        "hqdn3d=3.0:2.2:4.5:3.3,"
        "scale=1080:-2:flags=lanczos,"
        "unsharp=5:5:0.75:5:5:0.0,"
        "eq=contrast=1.08:brightness=0.01:saturation=1.18:gamma=1.02,"
        "colorbalance=bs=0.04:bm=0.02:rh=0.03:gh=0.01"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(input_path),
        "-vf", vf,
        "-an",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "14",
        "-pix_fmt", "yuv420p",
        str(enhanced_path),
    ]
    run_cmd(cmd)


def generate_christmas_audio(wav_path: Path, duration: float, sample_rate: int = 48000):
    """
    Sintetiza sinos de trenó sutis e acordes mágicos de celesta/sinos
    sincronizados com a passagem do Papai Noel (0.8s a 8.8s), com panning estéreo.
    """
    n_samples = int(duration * sample_rate)
    t = np.linspace(0.0, duration, n_samples, endpoint=False)
    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    rng = random.Random(2026)

    # 1. Sinos de trenó suaves (jingle bells) durante o voo (0.9s - 8.6s)
    bell_times = np.arange(0.9, 8.6, 0.24)
    for bt in bell_times:
        # Envelope de aproximação e afastamento
        progress = (bt - 0.9) / (8.6 - 0.9)
        env_flight = math.sin(math.pi * progress) ** 1.1
        pan = 0.15 + 0.70 * progress  # esquerda -> direita

        # Pequeno burst metálico de sino (harmônicos agudos)
        idx_start = int(bt * sample_rate)
        burst_len = int(0.18 * sample_rate)
        idx_end = min(n_samples, idx_start + burst_len)
        if idx_end <= idx_start:
            continue
        lt = np.linspace(0.0, (idx_end - idx_start) / sample_rate, idx_end - idx_start, endpoint=False)
        decay = np.exp(-lt * 22.0)
        sig = np.zeros_like(lt)
        for freq in (2637.0, 3136.0, 4186.0, 5274.0):
            f_jit = freq * (1.0 + rng.uniform(-0.015, 0.015))
            sig += np.sin(2.0 * math.pi * f_jit * lt)
        sig = sig * decay * 0.035 * env_flight

        left[idx_start:idx_end] += sig * (1.0 - pan * 0.7)
        right[idx_start:idx_end] += sig * (0.3 + pan * 0.7)

    # 2. Notas mágicas de celesta (acorde natalino quente) nos momentos-chave
    chimes = [
        (1.0, 1046.50, 0.20),  # C6 (perto da lua)
        (1.6, 1318.51, 0.28),  # E6
        (2.2, 1567.98, 0.35),  # G6
        (3.2, 1975.53, 0.45),  # B6
        (4.5, 2093.00, 0.58),  # C7
        (6.0, 1567.98, 0.72),  # G6
        (7.2, 1318.51, 0.84),  # E6
    ]
    for ct, freq, pan in chimes:
        idx_start = int(ct * sample_rate)
        note_len = int(1.8 * sample_rate)
        idx_end = min(n_samples, idx_start + note_len)
        if idx_end <= idx_start:
            continue
        lt = np.linspace(0.0, (idx_end - idx_start) / sample_rate, idx_end - idx_start, endpoint=False)
        attack = np.minimum(lt / 0.02, 1.0)
        decay = np.exp(-lt * 2.6)
        sig = (
            0.70 * np.sin(2.0 * math.pi * freq * lt)
            + 0.25 * np.sin(2.0 * math.pi * freq * 2.0 * lt)
            + 0.05 * np.sin(2.0 * math.pi * freq * 3.0 * lt)
        ) * attack * decay * 0.055

        left[idx_start:idx_end] += sig * (1.0 - pan * 0.65)
        right[idx_start:idx_end] += sig * (0.35 + pan * 0.65)

    stereo = np.stack([left, right], axis=1)
    stereo = np.clip(stereo, -0.95, 0.95)
    pcm = (stereo * 32767.0).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def load_santa_sprite(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGBA")
    arr = np.array(im, dtype=np.uint8)
    # Converter RGBA -> BGRA para OpenCV
    bgra = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGRA)
    return bgra


def rotate_and_scale_bgra(img: np.ndarray, target_width: int, angle_deg: float) -> np.ndarray:
    h, w = img.shape[:2]
    scale = target_width / float(w)
    new_w = max(2, int(round(w * scale)))
    new_h = max(2, int(round(h * scale)))
    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

    if abs(angle_deg) < 0.05:
        return resized

    # Padding para não cortar na rotação
    diag = int(math.hypot(new_w, new_h)) + 16
    canvas = np.zeros((diag, diag, 4), dtype=np.uint8)
    ox = (diag - new_w) // 2
    oy = (diag - new_h) // 2
    canvas[oy:oy + new_h, ox:ox + new_w] = resized

    M = cv2.getRotationMatrix2D((diag / 2.0, diag / 2.0), angle_deg, 1.0)
    rotated = cv2.warpAffine(
        canvas, M, (diag, diag),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )
    return rotated


def alpha_blend(dst: np.ndarray, src_bgra: np.ndarray, cx: int, cy: int, opacity: float = 1.0):
    """Compõe src_bgra centrado em (cx, cy) sobre dst (BGR float32 ou uint8)."""
    sh, sw = src_bgra.shape[:2]
    dh, dw = dst.shape[:2]

    x1 = cx - sw // 2
    y1 = cy - sh // 2
    x2 = x1 + sw
    y2 = y1 + sh

    sx1 = max(0, -x1)
    sy1 = max(0, -y1)
    sx2 = sw - max(0, x2 - dw)
    sy2 = sh - max(0, y2 - dh)

    dx1 = max(0, x1)
    dy1 = max(0, y1)
    dx2 = min(dw, x2)
    dy2 = min(dh, y2)

    if dx1 >= dx2 or dy1 >= dy2:
        return

    patch_src = src_bgra[sy1:sy2, sx1:sx2].astype(np.float32)
    alpha = (patch_src[:, :, 3:4] / 255.0) * opacity
    rgb_src = patch_src[:, :, :3]

    patch_dst = dst[dy1:dy2, dx1:dx2].astype(np.float32)
    blended = rgb_src * alpha + patch_dst * (1.0 - alpha)
    dst[dy1:dy2, dx1:dx2] = np.clip(blended, 0, 255).astype(dst.dtype)


def create_vignette(h: int, w: int, strength: float = 0.22) -> np.ndarray:
    y = np.linspace(-1.0, 1.0, h)[:, None]
    x = np.linspace(-1.0, 1.0, w)[None, :]
    r2 = (x * x * 0.85 + y * y * 1.0)
    mask = 1.0 - strength * np.clip(r2 - 0.35, 0.0, 1.5) / 1.15
    return mask[:, :, None].astype(np.float32)


def prepare_smoky_text(text_bgra: np.ndarray, frame_w: int, frame_h: int):
    """Pré-calcula camadas nítida e esfumaçadas do texto 'Feliz Natal'."""
    target_w = int(frame_w * 0.80)
    th, tw = text_bgra.shape[:2]
    target_h = max(2, int(round(th * (target_w / float(tw)))))
    sharp = cv2.resize(text_bgra, (target_w, target_h), interpolation=cv2.INTER_AREA).astype(np.float32)

    smoke_mid = cv2.GaussianBlur(sharp, (0, 0), sigmaX=10.0, sigmaY=10.0)
    smoke_wide = cv2.GaussianBlur(sharp, (0, 0), sigmaX=26.0, sigmaY=26.0)

    # Mapa de turbulência orgânica para efeito esfumaçado
    yy = np.linspace(0.0, math.pi * 6.0, target_h)[:, None]
    xx = np.linspace(0.0, math.pi * 12.0, target_w)[None, :]
    noise = (
        0.50
        + 0.28 * np.sin(xx * 0.9 + yy * 1.1)
        + 0.22 * np.cos(xx * 1.7 - yy * 1.4)
    ).astype(np.float32)

    x0 = (frame_w - target_w) // 2
    y0 = int(frame_h * 0.27) - target_h // 2
    return {
        "sharp": sharp,
        "smoke_mid": smoke_mid,
        "smoke_wide": smoke_wide,
        "noise": noise,
        "x0": x0,
        "y0": y0,
        "w": target_w,
        "h": target_h,
    }


def render_effects(enhanced_path: Path, composited_path: Path, santa_bgra: np.ndarray, text_bgra: np.ndarray):
    cap = cv2.VideoCapture(str(enhanced_path))
    if not cap.isOpened():
        raise RuntimeError(f"Não foi possível abrir {enhanced_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps

    print(f"[INFO] Vídeo aprimorado: {w}x{h} @ {fps:.2f}fps, {total_frames} frames ({duration:.2f}s)", flush=True)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(composited_path), fourcc, fps, (w, h))

    text_layers = prepare_smoky_text(text_bgra, w, h)
    max_reveal_x = -200.0

    rng = random.Random(20261225)

    # Pré-gerar estrelas no céu superior
    stars = []
    for i in range(75):
        stars.append({
            "x": rng.uniform(0.02, 0.98) * w,
            "y": rng.uniform(0.03, 0.44) * h,
            "r": rng.choice([1, 1, 1, 2, 2]),
            "phase": rng.uniform(0, 2 * math.pi),
            "speed": rng.uniform(1.8, 4.5),
            "bright": rng.uniform(0.45, 1.0),
            "glint": i < 10,
        })

    # Pré-gerar flocos de neve em 3 camadas de profundidade
    snowflakes = []
    for layer, count, size_rng, speed_rng, op_rng in [
        ("far", 65, (1.4, 2.4), (45, 75), (0.20, 0.38)),
        ("mid", 45, (2.8, 4.2), (85, 130), (0.35, 0.58)),
        ("near", 22, (5.5, 9.0), (140, 210), (0.16, 0.30)),
    ]:
        for _ in range(count):
            snowflakes.append({
                "layer": layer,
                "x": rng.uniform(0, w),
                "y": rng.uniform(0, h),
                "size": rng.uniform(*size_rng),
                "vy": rng.uniform(*speed_rng),
                "vx": rng.uniform(-22, 14),
                "sway_amp": rng.uniform(8, 22),
                "sway_freq": rng.uniform(0.8, 2.0),
                "phase": rng.uniform(0, 2 * math.pi),
                "opacity": rng.uniform(*op_rng),
            })

    # Partículas de poeira mágica dourada atrás do trenó
    stardust = []

    vignette = create_vignette(h, w, strength=0.22)
    y_norm = np.linspace(0.0, 1.0, h)[:, None].astype(np.float32)
    sky_vert_weight = np.clip((0.52 - y_norm) / 0.16, 0.0, 1.0)

    santa_start = 0.75
    santa_end = min(duration - 0.5, 8.85)

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        t = frame_idx / fps
        frame_f = frame.astype(np.float32)

        # Luminância e máscara do céu escuro (para estrelas)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
        dark_sky = np.clip((48.0 - gray) / 28.0, 0.0, 1.0) * sky_vert_weight

        # 1. Brilho lunar mágico (bloom suave na superlua nos primeiros 2.6s)
        if t < 2.8:
            upper_gray = gray[: int(h * 0.48), :]
            max_val = float(upper_gray.max())
            if max_val > 210:
                moon_mask = (upper_gray > 215).astype(np.float32)
                moon_glow = cv2.GaussianBlur(moon_mask, (0, 0), sigmaX=42, sigmaY=42)
                pulse = 0.88 + 0.12 * math.sin(t * 2.5)
                glow_color = np.array([185.0, 215.0, 255.0], dtype=np.float32)  # prata-dourado quente (BGR)
                frame_f[: int(h * 0.48), :] += moon_glow[:, :, None] * glow_color * (0.42 * pulse)

        # 2. Estrelas cintilantes no céu noturno
        star_layer = np.zeros_like(frame_f)
        for s in stars:
            # Leve deriva acompanhando o pan da câmera
            sx = int((s["x"] - t * 28.0) % w)
            sy = int(s["y"])
            twinkle = 0.45 + 0.55 * math.sin(t * s["speed"] + s["phase"])
            val = 255.0 * s["bright"] * twinkle
            color = (val * 0.95, val * 0.97, val)
            cv2.circle(star_layer, (sx, sy), s["r"], color, -1, lineType=cv2.LINE_AA)
            if s["glint"] and twinkle > 0.72:
                arm = int(4 + 4 * twinkle)
                cv2.line(star_layer, (sx - arm, sy), (sx + arm, sy), color, 1, cv2.LINE_AA)
                cv2.line(star_layer, (sx, sy - arm), (sx, sy + arm), color, 1, cv2.LINE_AA)
        frame_f += star_layer * dark_sky[:, :, None] * 0.85

        # Calcular posição do trenó neste frame (para sincronizar o texto atrás dele)
        santa_pose = None
        if santa_start <= t <= santa_end:
            p = (t - santa_start) / (santa_end - santa_start)
            cx = int((-0.18 + 1.36 * p) * w)
            arc_y = (0.34 - 0.16 * p - 0.03 * math.sin(math.pi * p)) * h
            bob_y = 11.0 * math.sin(t * 2.4)
            cy = int(arc_y + bob_y)
            santa_w = int(w * (0.38 - 0.10 * p))
            angle = 7.5 - 3.5 * math.cos(math.pi * p)
            edge_fade = min(p / 0.08, (1.0 - p) / 0.08, 1.0)
            tail_x = cx - int(santa_w * 0.36)
            tail_y = cy + int(santa_w * 0.06)
            max_reveal_x = max(max_reveal_x, float(tail_x))
            santa_pose = (cx, cy, santa_w, angle, edge_fade, tail_x, tail_y)
        elif t > santa_end:
            max_reveal_x = float(w + 300)

        # 2.5 Texto "Feliz Natal" dourado, esfumaçado e brilhante se formando atrás do trenó
        tx0, ty0 = text_layers["x0"], text_layers["y0"]
        tw, th = text_layers["w"], text_layers["h"]
        if max_reveal_x > tx0 - 40:
            col_x = np.arange(tx0, tx0 + tw, dtype=np.float32)[None, :]
            dist = max_reveal_x - col_x  # pixels após a passagem da traseira do trenó

            # Curva de revelação suave (esfumaçada -> nítida)
            reveal = np.clip((dist + 40.0) / 260.0, 0.0, 1.0)
            solid_w = np.clip((dist - 50.0) / 200.0, 0.0, 1.0)
            # Pico de névoa esfumaçada na frente de formação + aura contínua atrás
            smoke_front = np.sin(np.clip(reveal, 0.0, 1.0) * math.pi) ** 0.75
            smoke_w = np.clip(0.45 * solid_w + 0.95 * smoke_front, 0.0, 1.2)

            # Turbulência animada da fumaça
            shift = int((t * 36.0) % tw)
            noise_anim = np.roll(text_layers["noise"], shift, axis=1)
            smoke_mod = (0.65 + 0.65 * noise_anim) * smoke_w

            # Cintilação suave após formado
            shimmer = 0.92 + 0.08 * math.sin(t * 3.2)

            # Combinar camadas esfumaçadas (aditivo brilhante) + texto dourado nítido
            smoke_rgb = (
                text_layers["smoke_wide"][:, :, :3] * (text_layers["smoke_wide"][:, :, 3:4] / 255.0) * 0.75
                + text_layers["smoke_mid"][:, :, :3] * (text_layers["smoke_mid"][:, :, 3:4] / 255.0) * 0.85
            ) * smoke_mod[:, :, None] * shimmer

            roi = frame_f[ty0:ty0 + th, tx0:tx0 + tw]
            # Soma luminosa da fumaça dourada sobre o céu
            roi = roi + smoke_rgb

            # Composição alfa do texto nítido conforme se condensa
            sharp_alpha = (text_layers["sharp"][:, :, 3:4] / 255.0) * solid_w[:, :, None] * 0.94 * shimmer
            sharp_rgb = text_layers["sharp"][:, :, :3]
            roi = sharp_rgb * sharp_alpha + roi * (1.0 - sharp_alpha)
            frame_f[ty0:ty0 + th, tx0:tx0 + tw] = np.clip(roi, 0.0, 255.0)

            # Emitir faíscas extras na frente ativa onde o texto está se formando
            if santa_pose is not None and tx0 <= max_reveal_x <= tx0 + tw:
                for _ in range(4):
                    stardust.append({
                        "x": max_reveal_x + rng.uniform(-24, 18),
                        "y": ty0 + th * 0.5 + rng.uniform(-th * 0.35, th * 0.35),
                        "vx": rng.uniform(-28, 12),
                        "vy": rng.uniform(-16, 18),
                        "life": rng.uniform(0.5, 1.0),
                        "age": 0.0,
                        "size": rng.uniform(1.6, 3.4),
                        "sparkle": rng.random() < 0.4,
                    })

        # 3. Papai Noel passando de trenó ao fundo + poeira mágica dourada
        if santa_pose is not None:
            cx, cy, santa_w, angle, edge_fade, tail_x, tail_y = santa_pose
            santa_sprite = rotate_and_scale_bgra(santa_bgra, santa_w, angle)

            for _ in range(7):
                stardust.append({
                    "x": tail_x + rng.uniform(-14, 14),
                    "y": tail_y + rng.uniform(-12, 12),
                    "vx": rng.uniform(-38, -8),
                    "vy": rng.uniform(8, 34),
                    "life": rng.uniform(0.7, 1.3),
                    "age": 0.0,
                    "size": rng.uniform(1.5, 3.8),
                    "sparkle": rng.random() < 0.25,
                })

            # Compor Papai Noel na frente do texto que se forma atrás dele
            frame_u8 = np.clip(frame_f, 0, 255).astype(np.uint8)
            alpha_blend(frame_u8, santa_sprite, cx, cy, opacity=0.92 * edge_fade)
            frame_f = frame_u8.astype(np.float32)

        # Atualizar e desenhar poeira mágica dourada
        if stardust:
            dust_layer = np.zeros_like(frame_f)
            alive = []
            dt = 1.0 / fps
            for pt in stardust:
                pt["age"] += dt
                if pt["age"] >= pt["life"]:
                    continue
                pt["x"] += pt["vx"] * dt
                pt["y"] += pt["vy"] * dt
                life_ratio = 1.0 - (pt["age"] / pt["life"])
                px_i = int(pt["x"])
                py_i = int(pt["y"])
                if 0 <= px_i < w and 0 <= py_i < h:
                    intensity = life_ratio ** 1.4
                    # Dourado mágico quente (BGR)
                    col = (95.0 * intensity, 205.0 * intensity, 255.0 * intensity)
                    cv2.circle(dust_layer, (px_i, py_i), max(1, int(pt["size"])), col, -1, cv2.LINE_AA)
                    if pt["sparkle"] and life_ratio > 0.45:
                        arm = int(5 * life_ratio)
                        cv2.line(dust_layer, (px_i - arm, py_i), (px_i + arm, py_i), col, 1, cv2.LINE_AA)
                        cv2.line(dust_layer, (px_i, py_i - arm), (px_i, py_i + arm), col, 1, cv2.LINE_AA)
                alive.append(pt)
            stardust = alive
            dust_glow = cv2.GaussianBlur(dust_layer, (0, 0), sigmaX=4.5, sigmaY=4.5)
            frame_f += dust_layer * 0.9 + dust_glow * 0.75

        # 4. Neve caindo com profundidade (3 camadas)
        snow_far_mid = np.zeros_like(frame_f)
        snow_near = np.zeros_like(frame_f)
        for fl in snowflakes:
            fx = (fl["x"] + fl["vx"] * t + fl["sway_amp"] * math.sin(t * fl["sway_freq"] + fl["phase"])) % w
            fy = (fl["y"] + fl["vy"] * t) % h
            val = 245.0 * fl["opacity"]
            col = (val, val * 0.98, val * 0.95)
            if fl["layer"] == "near":
                cv2.circle(snow_near, (int(fx), int(fy)), int(fl["size"]), col, -1, cv2.LINE_AA)
            else:
                cv2.circle(snow_far_mid, (int(fx), int(fy)), max(1, int(fl["size"])), col, -1, cv2.LINE_AA)

        snow_near_blur = cv2.GaussianBlur(snow_near, (0, 0), sigmaX=4.0, sigmaY=4.0)
        frame_f += snow_far_mid * 0.85 + snow_near_blur * 0.80

        # 5. Brilho suave nas luzes da cidade (efeito natalino acolhedor)
        bright_lights = np.clip((gray - 205.0) / 50.0, 0.0, 1.0)
        bright_lights[: int(h * 0.42), :] = 0.0  # focar nas luzes da cidade abaixo
        city_glow = cv2.GaussianBlur(frame_f * bright_lights[:, :, None], (0, 0), sigmaX=12.0, sigmaY=12.0)
        frame_f += city_glow * 0.38

        # 6. Vinheta cinematográfica
        frame_f *= vignette

        writer.write(np.clip(frame_f, 0, 255).astype(np.uint8))
        frame_idx += 1

        if frame_idx % 60 == 0 or frame_idx == total_frames:
            print(f"[RENDER] Frame {frame_idx}/{total_frames} ({100.0 * frame_idx / total_frames:.1f}%)", flush=True)

    cap.release()
    writer.release()


def mux_final_video(composited_path: Path, input_path: Path, christmas_wav: Path, final_path: Path, has_audio: bool):
    """Codifica o vídeo final em H.264 High Quality (CRF 17) e mixa o áudio."""
    if has_audio:
        filter_complex = (
            "[1:a]highpass=f=70,afftdn=nf=-25,volume=0.85[orig];"
            "[2:a]volume=0.95[xmas];"
            "[orig][xmas]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", str(composited_path),
            "-i", str(input_path),
            "-i", str(christmas_wav),
            "-filter_complex", filter_complex,
            "-map", "0:v:0",
            "-map", "[aout]",
            "-c:v", "libx264",
            "-preset", "slow",
            "-crf", "17",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            "-c:a", "aac",
            "-b:a", "192k",
            str(final_path),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(composited_path),
            "-i", str(christmas_wav),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-shortest",
            "-c:v", "libx264",
            "-preset", "slow",
            "-crf", "17",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            "-c:a", "aac",
            "-b:a", "192k",
            str(final_path),
        ]
    run_cmd(cmd)


def main():
    if not INPUT_VIDEO.exists():
        print(f"Erro: vídeo de entrada não encontrado em {INPUT_VIDEO}", file=sys.stderr)
        sys.exit(1)
    if not SANTA_ASSET.exists():
        print(f"Erro: asset do Papai Noel não encontrado em {SANTA_ASSET}", file=sys.stderr)
        sys.exit(1)
    if not FELIZ_NATAL_ASSET.exists():
        print(f"Erro: asset de texto não encontrado em {FELIZ_NATAL_ASSET}", file=sys.stderr)
        sys.exit(1)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    meta = probe_video(INPUT_VIDEO)
    print(f"[INFO] Meta original: {meta}", flush=True)

    enhanced_path = WORK_DIR / "enhanced.mp4"
    composited_path = WORK_DIR / "composited.mp4"
    christmas_wav = WORK_DIR / "christmas_bells.wav"

    print("[1/4] Aprimorando qualidade (denoise, upscale 1080p, nitidez, color grading)...", flush=True)
    preprocess_video(INPUT_VIDEO, enhanced_path)

    print("[2/4] Gerando trilha sonora sutil de sinos natalinos...", flush=True)
    generate_christmas_audio(christmas_wav, meta["duration"])

    print("[3/4] Aplicando Papai Noel no trenó, texto 'Feliz Natal', poeira dourada, estrelas, neve e brilho...", flush=True)
    santa_bgra = load_santa_sprite(SANTA_ASSET)
    text_bgra = load_santa_sprite(FELIZ_NATAL_ASSET)
    render_effects(enhanced_path, composited_path, santa_bgra, text_bgra)

    print("[4/4] Codificando MP4 final de alta qualidade...", flush=True)
    mux_final_video(composited_path, INPUT_VIDEO, christmas_wav, FINAL_OUTPUT, meta["has_audio"])

    size_mb = FINAL_OUTPUT.stat().st_size / (1024 * 1024)
    print(f"[SUCESSO] Renderização concluída: {FINAL_OUTPUT} ({size_mb:.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
