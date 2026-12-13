package lab;
/** Deterministic warning latch. Sigmoid scores are not calibrated probabilities. */
final class WarningState {
    record Config(double sirenThreshold,double hornThreshold,int confirmWindows,double holdSeconds,double cooldownSeconds,double duckRatio,double restoreSeconds){
        Config{if(!Double.isFinite(sirenThreshold)||!Double.isFinite(hornThreshold)||sirenThreshold<=0||sirenThreshold>1||hornThreshold<=0||hornThreshold>1||confirmWindows<1||confirmWindows>5||!Double.isFinite(holdSeconds)||holdSeconds<.2||holdSeconds>10||!Double.isFinite(cooldownSeconds)||cooldownSeconds<1||cooldownSeconds>60||!Double.isFinite(duckRatio)||duckRatio<0||duckRatio>1||!Double.isFinite(restoreSeconds)||restoreSeconds<.1||restoreSeconds>15)throw new IllegalArgumentException("Invalid warning settings");}
    }
    record Decision(boolean active,boolean cue,boolean changed,double musicFactor,String state){}
    // The two classes share ducking, never positive evidence or a refractory period.
    private static final class Channel {
        int hits;
        boolean latched;
        Long lowSince,lastCue;
        boolean update(double score,double threshold,Config cfg,long now) {
            hits=score>=threshold?Math.min(cfg.confirmWindows(),hits+1):0;
            if(latched) {
                if(score>=threshold*.65)lowSince=null;
                else if(lowSince==null)lowSince=now;
                else if(now-lowSince>=cfg.holdSeconds()*1000)end();
                return false;
            }
            if(hits<cfg.confirmWindows())return false;
            latched=true;
            if(lastCue!=null&&now-lastCue<cfg.cooldownSeconds()*1000)return false;
            lastCue=now;
            return true;
        }
        void gap(){hits=0;lowSince=null;}
        void end(){gap();latched=false;}
        void reset(){end();lastCue=null;}
    }
    private final Channel sirens=new Channel(),horns=new Channel();
    private Config config;
    private boolean active;
    private double from=1,to=1;
    private long transition;
    private double duration=1;
    WarningState(Config config){this.config=config;}
    synchronized void configure(Config value,long now){
        config=value;
        discontinuity();
        if(active)fade(value.duckRatio(),150,now);
    }
    synchronized Decision observe(double siren,double horn,long now){
        if(!Double.isFinite(siren)||!Double.isFinite(horn)||siren<0||siren>1||horn<0||horn>1)
            throw new IllegalArgumentException("Invalid actual scores");
        boolean sirenCue=sirens.update(siren,config.sirenThreshold(),config,now);
        boolean hornCue=horns.update(horn,config.hornThreshold(),config,now);
        boolean wasActive=active;
        active=sirens.latched||horns.latched;
        if(active!=wasActive){
            if(active)fade(config.duckRatio(),150,now);
            else fade(1,config.restoreSeconds()*1000,now);
        }
        double gain=factor(now);
        String phase=active?"ALERT":gain<.999?"RESTORING":sirens.hits+horns.hits>0?"CANDIDATE":"IDLE";
        return new Decision(active,sirenCue||hornCue,active!=wasActive,gain,phase);
    }
    private void fade(double target,double milliseconds,long now){from=factor(now);to=target;transition=now;duration=Math.max(1,milliseconds);}
    synchronized double factor(long now){double t=Math.max(0,Math.min(1,(now-transition)/duration));return from+(to-from)*t;}
    synchronized void end(long now){active=false;sirens.end();horns.end();fade(1,config.restoreSeconds()*1000,now);}
    synchronized void reset(){active=false;sirens.reset();horns.reset();from=to=1;transition=0;}
    synchronized boolean active(){return active;}
    /** Missing contexts cannot count as consecutive evidence or verified low-sound duration. */
    synchronized void discontinuity(){sirens.gap();horns.gap();}
}
