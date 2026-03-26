from CanaveralPadBusyAPI import get_pad_block_windows
from CanaveralPadBusyAPI import merge_windows

# Launch Pad API no go windows get
noGoWindows = get_pad_block_windows()

for start, end in noGoWindows:
    print(f"NO GO: {start} → {end}")