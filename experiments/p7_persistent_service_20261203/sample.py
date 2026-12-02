import csv,sys,time,psutil,pynvml as nv
nv.nvmlInit();gpu=nv.nvmlDeviceGetHandleByIndex(0);root=psutil.Process(int(sys.argv[1]))
with open(sys.argv[2],'w',buffering=1) as f:
    w=csv.writer(f);w.writerow(['monotonic_ns','gpu_util_pct','board_bytes','process_tree_rss_bytes'])
    while True:
        rss=0
        for proc in [root]+root.children(recursive=True):
            try:rss+=proc.memory_info().rss
            except psutil.NoSuchProcess:pass
        w.writerow([time.monotonic_ns(),nv.nvmlDeviceGetUtilizationRates(gpu).gpu,nv.nvmlDeviceGetMemoryInfo(gpu).used,rss])
        time.sleep(.1)
