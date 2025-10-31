import os
import wave
import struct
import math

def create_wav_file(filename, frequency, duration, sample_rate=22050, amplitude=0.3):
    """Tạo file WAV đơn giản với tần số cho trước"""
    try:
        # Tạo thư mục sounds nếu chưa có
        sounds_dir = os.path.join(os.path.dirname(__file__), 'sounds')
        if not os.path.exists(sounds_dir):
            os.makedirs(sounds_dir)
        
        filepath = os.path.join(sounds_dir, filename)
        
        # Tạo dữ liệu âm thanh
        frames = int(duration * sample_rate)
        wav_data = []
        
        for i in range(frames):
            time = i / sample_rate
            # Tạo sóng sin với envelope để giảm độ ồn
            envelope = math.exp(-time * 3)  # Giảm dần
            wave_value = amplitude * envelope * math.sin(2 * math.pi * frequency * time)
            # Chuyển đổi sang 16-bit integer
            sample = int(wave_value * 32767)
            # Stereo: left và right channel giống nhau
            wav_data.append(struct.pack('<hh', sample, sample))
        
        # Ghi file WAV
        with wave.open(filepath, 'wb') as wav_file:
            wav_file.setnchannels(2)  # Stereo
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(b''.join(wav_data))
        
        print(f"Created {filename}")
        return True
        
    except Exception as e:
        print(f"Error creating {filename}: {e}")
        return False

def create_all_sounds():
    """Tạo tất cả file âm thanh cần thiết"""
    sounds = {
        'paddle_hit.wav': {'frequency': 800, 'duration': 0.1},
        'wall_hit.wav': {'frequency': 400, 'duration': 0.15},
        'goal.wav': {'frequency': 600, 'duration': 0.5},
        'menu_select.wav': {'frequency': 1000, 'duration': 0.05},
        'game_start.wav': {'frequency': 440, 'duration': 0.3}
    }
    
    print("Creating sound files...")
    success_count = 0
    
    for filename, params in sounds.items():
        if create_wav_file(filename, params['frequency'], params['duration']):
            success_count += 1
    
    print(f"Created {success_count}/{len(sounds)} sound files successfully!")

if __name__ == "__main__":
    create_all_sounds()
