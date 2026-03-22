from CanaveralPadBusyAPI import get_pad_block_windows

windows = get_pad_block_windows()

for start, end in windows:
    print(f"NO GO: {start} → {end}")