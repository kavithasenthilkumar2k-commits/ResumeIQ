"""Request caps and bounded per-client throttling for one application process."""
import threading,time
from collections import OrderedDict
class Limiter:
    def __init__(self,max_keys=10000):
        self.lock=threading.Lock();self.data=OrderedDict();self.max_keys=max_keys
    def allowed(self,key,limit,window):
        now=time.monotonic()
        with self.lock:
            count,until=self.data.get(key,(0,now+window))
            if until<=now:count,until=0,now+window
            if count>=limit:return False,max(1,int(until-now))
            self.data[key]=(count+1,until);self.data.move_to_end(key)
            while len(self.data)>self.max_keys:self.data.popitem(last=False)
            return True,0
