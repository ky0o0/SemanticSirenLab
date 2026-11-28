package lab;
/** Deterministic warning latch. Sigmoid scores are not calibrated probabilities. */
final class WarningState {
    record Config(double sirenThreshold,double hornThreshold,int confirmWindows,double holdSeconds,double cooldownSeconds,double duckRatio,double restoreSeconds){
        Config{if(!Double.isFinite(sirenThreshold)||!Double.isFinite(hornThreshold)||sirenThreshold<=0||sirenThreshold>1||hornThreshold<=0||hornThreshold>1||confirmWindows<1||confirmWindows>5||!Double.isFinite(holdSeconds)||holdSeconds<.2||holdSeconds>10||!Double.isFinite(cooldownSeconds)||cooldownSeconds<1||cooldownSeconds>60||!Double.isFinite(duckRatio)||duckRatio<0||duckRatio>1||!Double.isFinite(restoreSeconds)||restoreSeconds<.1||restoreSeconds>15)throw new IllegalArgumentException("Invalid warning settings");}
    }
    record Decision(boolean active,boolean cue,boolean changed,double musicFactor,String state){}
    private Config config;private boolean active;private int hits;private long lowSince=-1,lastCue=-1;private double from=1,to=1;private long transition;private double duration=1;
    WarningState(Config config){this.config=config;}
    synchronized void configure(Config value,long now){config=value;hits=0;lowSince=-1;if(active)fade(value.duckRatio(),150,now);}
    synchronized Decision observe(double siren,double horn,long now){
        if(!Double.isFinite(siren)||!Double.isFinite(horn)||siren<0||siren>1||horn<0||horn>1)throw new IllegalArgumentException("Invalid actual scores");
        boolean high=siren>=config.sirenThreshold()||horn>=config.hornThreshold();boolean low=siren<config.sirenThreshold()*.65&&horn<config.hornThreshold()*.65;
        hits=high?hits+1:0;boolean changed=false,cue=false;
        if(active){
            if(!low)lowSince=-1;else if(lowSince<0)lowSince=now;
            if(lowSince>=0&&now-lowSince>=config.holdSeconds()*1000){active=false;changed=true;hits=0;fade(1,config.restoreSeconds()*1000,now);}
        }else if(hits>=config.confirmWindows()){
            active=true;changed=true;lowSince=-1;fade(config.duckRatio(),150,now);
            if(lastCue<0||now-lastCue>=config.cooldownSeconds()*1000){cue=true;lastCue=now;}
        }
        return new Decision(active,cue,changed,factor(now),active?"ALERT":factor(now)<.999?"RESTORING":hits>0?"CANDIDATE":"IDLE");
    }
    private void fade(double target,double milliseconds,long now){from=factor(now);to=target;transition=now;duration=Math.max(1,milliseconds);}
    synchronized double factor(long now){double t=Math.max(0,Math.min(1,(now-transition)/duration));return from+(to-from)*t;}
    synchronized void end(long now){active=false;hits=0;lowSince=-1;fade(1,config.restoreSeconds()*1000,now);}
    synchronized void reset(){active=false;hits=0;lowSince=-1;lastCue=-1;from=to=1;transition=0;}
    synchronized boolean active(){return active;}
    /** Missing contexts cannot count as consecutive evidence or verified low-sound duration. */
    synchronized void discontinuity(){hits=0;lowSince=-1;}
}
