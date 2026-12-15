"""Single training run with bounded cache allocation and process-group cleanup."""
import os,fcntl,sys,signal,time,subprocess,psutil
from pathlib import Path
from contextlib import contextmanager

@contextmanager
def one_run():
    with open('cache/training.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def checked_run(args):
    p=subprocess.Popen(args,start_new_session=True)
    def shutdown(*args):
        if p.poll() is None:
            os.killpg(p.pid,signal.SIGTERM)
        raise SystemExit(130)
    for sig in (signal.SIGINT,signal.SIGHUP,signal.SIGTERM):signal.signal(sig,shutdown)
    while p.poll() is None:
        if Path('cache/STOP').exists() or psutil.virtual_memory().available<32*2**30:
            print('stopping this run: stop marker or low available memory',flush=True)
            shutdown()
        time.sleep(2)
    return p.returncode

if __name__=='__main__':
    with one_run():
        if Path('cache/STOP').exists():raise SystemExit('stop marker present')
        sys.exit(checked_run(sys.argv[1:]))
