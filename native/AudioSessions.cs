// Windows Core Audio session controller. No endpoint/system-master-volume interface.
// COM ABI constants follow Microsoft Windows SDK audiopolicy.h/mmdeviceapi.h.
using System;
using System.IO;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

[ComImport,Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMEnumerator {}
[ComImport,Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMMEnumerator {
 [PreserveSig]int EnumAudioEndpoints(int flow,uint mask,out IMMCollection devices);
 [PreserveSig]int GetDefaultAudioEndpoint(int flow,int role,out IMMDevice device);
}
[ComImport,Guid("0BD7A1BE-7A1A-44DB-8397-CC5392387B5E"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMMCollection {
 [PreserveSig]int GetCount(out uint count);[PreserveSig]int Item(uint index,out IMMDevice device);
}
[ComImport,Guid("D666063F-1587-4E43-81F1-B948E807363F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMMDevice {
 [PreserveSig]int Activate(ref Guid iid,uint context,IntPtr param,[MarshalAs(UnmanagedType.IUnknown)]out object instance);
 [PreserveSig]int OpenPropertyStore(uint mode,out IntPtr store);
 [PreserveSig]int GetId([MarshalAs(UnmanagedType.LPWStr)]out string id);
 [PreserveSig]int GetState(out uint state);
}
[ComImport,Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISessionManager {
 [PreserveSig]int GetAudioSessionControl(ref Guid id,uint flags,out IntPtr control);
 [PreserveSig]int GetSimpleAudioVolume(ref Guid id,uint flags,out IntPtr volume);
 [PreserveSig]int GetSessionEnumerator(out ISessionEnumerator enumerator);
}
[ComImport,Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISessionEnumerator {
 [PreserveSig]int GetCount(out int count);[PreserveSig]int GetSession(int index,[MarshalAs(UnmanagedType.IUnknown)]out object session);
}
[ComImport,Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISessionControl {
 [PreserveSig]int GetState(out int state);
 [PreserveSig]int GetDisplayName([MarshalAs(UnmanagedType.LPWStr)]out string name);
 [PreserveSig]int SetDisplayName([MarshalAs(UnmanagedType.LPWStr)]string name,ref Guid context);
 [PreserveSig]int GetIconPath([MarshalAs(UnmanagedType.LPWStr)]out string path);
 [PreserveSig]int SetIconPath([MarshalAs(UnmanagedType.LPWStr)]string path,ref Guid context);
 [PreserveSig]int GetGroupingParam(out Guid group);[PreserveSig]int SetGroupingParam(ref Guid group,ref Guid context);
 [PreserveSig]int RegisterAudioSessionNotification(IntPtr events);[PreserveSig]int UnregisterAudioSessionNotification(IntPtr events);
 [PreserveSig]int GetSessionIdentifier([MarshalAs(UnmanagedType.LPWStr)]out string id);
 [PreserveSig]int GetSessionInstanceIdentifier([MarshalAs(UnmanagedType.LPWStr)]out string id);
 [PreserveSig]int GetProcessId(out uint pid);[PreserveSig]int IsSystemSoundsSession();[PreserveSig]int SetDuckingPreference([MarshalAs(UnmanagedType.Bool)]bool optOut);
}
[ComImport,Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISessionVolume {
 [PreserveSig]int SetMasterVolume(float value,ref Guid context);[PreserveSig]int GetMasterVolume(out float value);
 [PreserveSig]int SetMute([MarshalAs(UnmanagedType.Bool)]bool mute,ref Guid context);[PreserveSig]int GetMute([MarshalAs(UnmanagedType.Bool)]out bool mute);
}
public static class LabAudioSessions {
 class Session { public string Id,Name;public uint Pid;public int State;public ISessionVolume Volume; }
 class Lease { public Session Session;public float Baseline,Last,From,To;public DateTime Start;public double Duration; }
 static JavaScriptSerializer json=new JavaScriptSerializer();static Guid context=Guid.NewGuid();
 static Dictionary<string,Session> sessions=new Dictionary<string,Session>();static Dictionary<string,Lease> owned=new Dictionary<string,Lease>();
 static HashSet<string> overridden=new HashSet<string>();static string journal;static int parentId;static string notice="";
 static void Check(int hr){if(hr<0)Marshal.ThrowExceptionForHR(hr);}
 static float Read(Session s){float value;Check(s.Volume.GetMasterVolume(out value));return value;}
 static void Set(Session s,float value){Check(s.Volume.SetMasterVolume(Math.Max(0,Math.Min(1,value)),ref context));}
 static string Hash(string text){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(Encoding.UTF8.GetBytes(text))).Replace("-","");}
 static List<object> List(){
  var found=new Dictionary<string,Session>();var rows=new List<object>();var e=(IMMEnumerator)new MMEnumerator();IMMCollection devices;
  Check(e.EnumAudioEndpoints(0,1,out devices));uint count;Check(devices.GetCount(out count));
  for(uint d=0;d<count;d++){
   IMMDevice device;Check(devices.Item(d,out device));string deviceId;Check(device.GetId(out deviceId));object manager;Guid iid=new Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F");
   Check(device.Activate(ref iid,23,IntPtr.Zero,out manager));ISessionEnumerator enumerator;Check(((ISessionManager)manager).GetSessionEnumerator(out enumerator));int n;Check(enumerator.GetCount(out n));
   for(int i=0;i<n;i++)try{
    object raw;Check(enumerator.GetSession(i,out raw));var c=(ISessionControl)raw;uint pid;Check(c.GetProcessId(out pid));if(pid==0||pid==parentId||pid==Process.GetCurrentProcess().Id||c.IsSystemSoundsSession()==0)continue;
    int state;Check(c.GetState(out state));if(state==2)continue;string instance;Check(c.GetSessionInstanceIdentifier(out instance));string name=Process.GetProcessById((int)pid).ProcessName;
    var s=new Session{Id=Hash(deviceId+instance),Name=name,Pid=pid,State=state,Volume=(ISessionVolume)raw};bool mute;Check(s.Volume.GetMute(out mute));found[s.Id]=s;
    rows.Add(new{id=s.Id,name=s.Name,pid=s.Pid,state=state,muted=mute,volume=Read(s),output_slot=d+1});
   }catch(Exception){/* Expired/disappearing sessions are not controllable. */}
   Marshal.ReleaseComObject(enumerator);Marshal.ReleaseComObject(manager);Marshal.ReleaseComObject(device);
  }
  Marshal.ReleaseComObject(devices);Marshal.ReleaseComObject(e);sessions=found;return rows;
 }
 static void Save(){
  var rows=new List<object>();foreach(var x in owned.Values)rows.Add(new{id=x.Session.Id,baseline=x.Baseline,last=x.Last});
  Directory.CreateDirectory(Path.GetDirectoryName(journal));string temp=journal+".pending";File.WriteAllText(temp,json.Serialize(rows),Encoding.UTF8);if(File.Exists(journal))File.Replace(temp,journal,null);else File.Move(temp,journal);
 }
 static void Recover(){
  if(!File.Exists(journal))return;
  try{var rows=json.DeserializeObject(File.ReadAllText(journal)) as object[];foreach(var item in rows){var r=(Dictionary<string,object>)item;Session s;if(sessions.TryGetValue((string)r["id"],out s)&&Math.Abs(Read(s)-Convert.ToSingle(r["last"]))<.005)Set(s,Convert.ToSingle(r["baseline"]));}}catch(Exception e){notice="Recovery could not restore a disappeared session: "+e.GetType().Name;}
  if(File.Exists(journal))File.Delete(journal);
 }
 static void Restore(double seconds){foreach(var x in owned.Values){x.From=x.Last;x.To=x.Baseline;x.Start=DateTime.UtcNow;x.Duration=seconds;}overridden.Clear();}
 static void Tick(){
  foreach(string id in new List<string>(owned.Keys))try{
   Lease x=owned[id];float current=Read(x.Session);
   if(Math.Abs(current-x.Last)>.005){owned.Remove(id);overridden.Add(id);notice="Manual volume change respected; original baseline not forced";Save();continue;}
   double t=x.Duration<=0?1:Math.Min(1,(DateTime.UtcNow-x.Start).TotalSeconds/x.Duration);float next=(float)(x.From+(x.To-x.From)*t);
   if(Math.Abs(next-x.Last)>.0001){x.Last=next;Save();Set(x.Session,next);}
   if(t>=1&&Math.Abs(x.To-x.Baseline)<.0001){owned.Remove(id);Save();}
  }catch(Exception){owned.Remove(id);notice="Audio session disappeared; new sessions are not modified";Save();}
 }
 static object Handle(Dictionary<string,object> c){
  string cmd=(string)c["cmd"];
  if(cmd=="list")return new{sessions=List(),notice=notice,scope="per-session only; system endpoint volume never used"};
  if(cmd=="heartbeat")return new{owned=owned.Count,notice=notice};
  if(cmd=="probe"){
   if(owned.Count>0)throw new Exception("Restore active leases before probing");
   Session s;if(!sessions.TryGetValue((string)c["id"],out s))throw new Exception("Refresh and select an existing session");
   float baseline=Read(s);bool mute;Check(s.Volume.GetMute(out mute));float target=(s.State==0||mute)?baseline*.5f:baseline;bool pass=false;
   owned[s.Id]=new Lease{Session=s,Baseline=baseline,Last=target,From=target,To=baseline,Start=DateTime.UtcNow,Duration=0};Save();
   try{Set(s,target);pass=Math.Abs(Read(s)-target)<.005;}finally{if(Math.Abs(Read(s)-target)<.005)Set(s,baseline);owned.Remove(s.Id);Save();}
   return new{passed=pass,ratio_tested=(s.State==0||mute),original=baseline,restored=Read(s),note=(s.State==0||mute)?"Inactive/muted session: 50% roundtrip without playback":"Active unmuted: same-value API probe only, no audible change"};
  }
  if(cmd=="restore"){double seconds=Convert.ToDouble(c["seconds"]);if(Double.IsNaN(seconds)||Double.IsInfinity(seconds)||seconds<0||seconds>15)throw new Exception("Invalid restore time");Restore(seconds);return new{restoring=true};}
  if(cmd=="duck"){
   if(!c.ContainsKey("armed")||!(bool)c["armed"])throw new Exception("External volume changes require explicit arming");double ratio=Convert.ToDouble(c["ratio"]);if(Double.IsNaN(ratio)||ratio<0||ratio>1)throw new Exception("Invalid duck ratio");
   foreach(object key in (object[])c["ids"]){string id=(string)key;Session s;if(!sessions.TryGetValue(id,out s)||overridden.Contains(id))continue;Lease x;
    if(!owned.TryGetValue(id,out x)){float baseline=Read(s);x=new Lease{Session=s,Baseline=baseline,Last=baseline};owned[id]=x;}
    x.From=x.Last;x.To=(float)(x.Baseline*ratio);x.Start=DateTime.UtcNow;x.Duration=.15;Save();
   }return new{owned=owned.Count};
  }
  throw new Exception("Unknown session command");
 }
 public static void Run(int parent,string journalPath){
  bool first;var gate=new System.Threading.Mutex(true,"Local\\SemanticSirenLab.AudioSessions."+Hash(Path.GetFullPath(journalPath).ToUpperInvariant()),out first);
  if(!first){Console.WriteLine(json.Serialize(new{ready=false,error="Another app owns the session controller; use its controls or built-in music"}));gate.Dispose();return;}
  parentId=parent;journal=journalPath;DateTime heartbeat=DateTime.UtcNow;var parentProcess=Process.GetProcessById(parent);Task<string> pending=null;
  try{
   List();Recover();Console.WriteLine(json.Serialize(new{ready=true,protocol="AS01",scope="per-session, no system master"}));
   while(!parentProcess.HasExited){
    // .NET Framework Console.In is synchronized: ReadLineAsync can block inline.
    // A separate read task keeps fades and the parent/heartbeat watchdog ticking.
    if(pending==null)pending=Task.Run(()=>Console.In.ReadLine());
    if(pending.Wait(40)){
     string line=pending.Result;pending=null;if(line==null)break;
     Dictionary<string,object> c=null;object id=null;
     try{c=(Dictionary<string,object>)json.DeserializeObject(line);id=c["seq"];heartbeat=DateTime.UtcNow;if((string)c["cmd"]=="shutdown")break;Console.WriteLine(json.Serialize(new{seq=id,ok=true,result=Handle(c)}));}
     catch(Exception e){Console.WriteLine(json.Serialize(new{seq=id,ok=false,error=e.Message}));}
    }
    Tick();if((DateTime.UtcNow-heartbeat).TotalSeconds>5&&owned.Count>0){Restore(0);Tick();notice="Heartbeat lost; session baseline restored";}
    if((DateTime.UtcNow-heartbeat).TotalSeconds>15)break;
   }
  }finally{try{Restore(0);Tick();}finally{gate.ReleaseMutex();gate.Dispose();}}
 }
}
