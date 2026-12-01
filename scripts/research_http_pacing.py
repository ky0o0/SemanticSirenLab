"""Conservative persistent request pacing for the E130 public dataset route.

No credentials, proxy rotation, quota override or automatic retry. Deferred work
returns to the existing hourly scheduler instead of sleeping for an hour.
"""
import json,math,re,time
from email.utils import parsedate_to_datetime
from datetime import timezone


class DeferredUntil(RuntimeError):
    def __init__(self,epoch):
        self.epoch=float(epoch);super().__init__('Request deferred by persistent research pacing')


def next_allowed(state,now):
    recent=sorted(float(v) for v in state.get('request_epochs',[]) if float(v)>now-3600)
    until=max(now,float(state.get('server_not_before_epoch',0)))
    if recent:until=max(until,recent[-1]+4)
    if len(recent)>=40:until=max(until,recent[-40]+3600)
    return until,recent


def rate_deadline(headers,now):
    # Unknown limits: wait at least one hour. Honor a longer explicit server wait.
    until=now+3600
    retry=headers.get('Retry-After','').strip()
    if retry:
        try:
            seconds=float(retry)
            if math.isfinite(seconds) and seconds>=0:until=max(until,now+seconds)
        except ValueError:
            try:
                parsed=parsedate_to_datetime(retry)
                if parsed.tzinfo is None:parsed=parsed.replace(tzinfo=timezone.utc)
                until=max(until,parsed.timestamp())
            except (ValueError,TypeError,OverflowError):pass
    # HF documents relative reset t= seconds in the standard RateLimit header.
    for value in re.findall(r'(?:^|[;,])\s*t\s*=\s*(\d+)',headers.get('RateLimit','')):
        until=max(until,now+int(value))
    return until


class Pacer:
    def __init__(self,path):self.path=path
    def read(self):
        if not self.path.exists():raise FileNotFoundError('Pacing state required; do not silently reset quota history')
        return json.loads(self.path.read_text(encoding='utf-8'))
    def save(self,state):
        temp=self.path.with_suffix('.partial');temp.write_text(json.dumps(state,indent=2)+'\n',encoding='utf-8');temp.replace(self.path)
    def reserve(self):
        state=self.read();now=time.time();until,recent=next_allowed(state,now)
        if until>now+4.01:raise DeferredUntil(until)
        if until>now:time.sleep(until-now)
        now=time.time();until,recent=next_allowed(state,now)
        if until>now+.001:raise DeferredUntil(until)
        recent.append(now);state['request_epochs']=recent;self.save(state)
    def honor_429(self,headers):
        state=self.read();state['server_not_before_epoch']=max(float(state.get('server_not_before_epoch',0)),rate_deadline(headers,time.time()))
        self.save(state)
