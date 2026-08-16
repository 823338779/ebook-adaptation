import json
import sys
import wave

import numpy as np


def load_wav(path):
    with wave.open(path, "rb") as fh:
        sample_rate = fh.getframerate()
        channels = fh.getnchannels()
        width = fh.getsampwidth()
        frames = fh.readframes(fh.getnframes())
    if width != 2:
        raise ValueError(f"expected 16-bit PCM, got {width * 8}-bit")
    signal = np.frombuffer(frames, dtype="<i2").astype(np.float64) / 32768.0
    if channels > 1:
        signal = signal.reshape(-1, channels).mean(axis=1)
    return sample_rate, signal


def analyze(path):
    sample_rate, signal = load_wav(path)
    duration = len(signal) / sample_rate
    frame_size = int(sample_rate * 0.04)
    hop = int(sample_rate * 0.01)
    window = np.hanning(frame_size)
    rms_values = []
    centroids = []
    pitches = []
    min_lag = int(sample_rate / 320.0)
    max_lag = int(sample_rate / 75.0)
    for start in range(0, len(signal) - frame_size, hop):
        frame = signal[start : start + frame_size]
        rms = float(np.sqrt(np.mean(frame * frame)))
        rms_values.append(rms)
        if rms < 0.012:
            continue
        weighted = frame * window
        spectrum = np.abs(np.fft.rfft(weighted))
        frequencies = np.fft.rfftfreq(frame_size, 1.0 / sample_rate)
        total = spectrum.sum()
        if total > 0:
            centroids.append(float((spectrum * frequencies).sum() / total))
        centered = weighted - weighted.mean()
        corr = np.correlate(centered, centered, mode="full")[frame_size - 1 :]
        segment = corr[min_lag:max_lag]
        if segment.size:
            lag = int(np.argmax(segment)) + min_lag
            confidence = corr[lag] / max(corr[0], 1e-12)
            if confidence > 0.25:
                pitches.append(sample_rate / lag)
    rms_array = np.asarray(rms_values)
    voiced = rms_array[rms_array >= 0.012]
    return {
        "file": path,
        "duration_sec": round(duration, 3),
        "median_f0_hz": round(float(np.median(pitches)), 1) if pitches else None,
        "f0_p10_hz": round(float(np.percentile(pitches, 10)), 1) if pitches else None,
        "f0_p90_hz": round(float(np.percentile(pitches, 90)), 1) if pitches else None,
        "spectral_centroid_hz": round(float(np.median(centroids)), 1) if centroids else None,
        "rms_dbfs": round(float(20 * np.log10(max(np.sqrt(np.mean(signal * signal)), 1e-12))), 1),
        "voiced_rms_dbfs": round(float(20 * np.log10(max(np.median(voiced), 1e-12))), 1) if voiced.size else None,
        "silence_ratio": round(float(np.mean(rms_array < 0.012)), 3) if rms_array.size else None,
    }


print(json.dumps([analyze(path) for path in sys.argv[1:]], ensure_ascii=False, indent=2))
