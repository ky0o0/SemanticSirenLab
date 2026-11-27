import platform,sys
import numpy,psutil,scipy,soundfile,torch
print('Python:',sys.version)
print('CPU PyTorch:',torch.__version__)
print('NumPy / SciPy / SoundFile / psutil:',numpy.__version__,scipy.__version__,soundfile.__version__,psutil.__version__)
print('Logical processors:',psutil.cpu_count())
print('Runtime:',platform.platform())
print('CUDA required/used: false; microphone/playback not opened')
