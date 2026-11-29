package lab;
import java.io.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.function.BooleanSupplier;

/** Staged pair publication with handled-error rollback, not crash-atomic multi-file IO. */
final class PairedFileExport {
    record Part(Path target,byte[] bytes,boolean replaceApproved){}
    private static final class Stage {
        final Part part;Path staged,backup;byte[] priorHash,newHash;boolean published,retainBackup;
        Stage(Part part){this.part=part;}
    }
    private static void check(BooleanSupplier cancelled)throws InterruptedIOException{if(cancelled.getAsBoolean()||Thread.currentThread().isInterrupted())throw new InterruptedIOException("Paired export cancelled");}
    private static byte[] hash(Path file)throws IOException{try{MessageDigest digest=MessageDigest.getInstance("SHA-256");try(InputStream in=Files.newInputStream(file)){byte[] block=new byte[65536];int n;while((n=in.read(block))!=-1)digest.update(block,0,n);}return digest.digest();}catch(NoSuchAlgorithmException e){throw new AssertionError(e);}}
    private static void move(Path from,Path to,boolean replace)throws IOException{
        if(!replace){Files.move(from,to);return;}
        try{Files.move(from,to,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}catch(AtomicMoveNotSupportedException e){Files.move(from,to,StandardCopyOption.REPLACE_EXISTING);}
    }
    private static void originalUnchanged(Stage s)throws IOException{
        Path target=s.part.target();
        if(s.backup==null){if(Files.exists(target,LinkOption.NOFOLLOW_LINKS))throw new FileAlreadyExistsException("Export destination appeared after approval");}
        else if(Files.isSymbolicLink(target)||!Files.isRegularFile(target)||!Arrays.equals(hash(target),s.priorHash))throw new IOException("Export destination changed while staging; preserved");
    }
    static void write(Part first,Part second,BooleanSupplier cancelled)throws IOException{
        List<Stage> stages=new ArrayList<>();Path parent=null;
        for(Part p:List.of(first,second)){
            Path target=p.target().toAbsolutePath().normalize();
            if(parent==null)parent=target.getParent();
            if(parent==null||!parent.equals(target.getParent())||!Files.isDirectory(parent))throw new IOException("Paired exports require one existing destination folder");
            if(target.equals(first.target().toAbsolutePath().normalize())&&!stages.isEmpty()||!stages.isEmpty()&&Files.exists(target)&&Files.exists(stages.get(0).part.target())&&Files.isSameFile(target,stages.get(0).part.target()))throw new IOException("Paired export destinations must differ");
            stages.add(new Stage(new Part(target,p.bytes(),p.replaceApproved())));
        }
        try{
            for(Stage s:stages){
                check(cancelled);Path target=s.part.target();
                if(Files.exists(target,LinkOption.NOFOLLOW_LINKS)){
                    if(!s.part.replaceApproved())throw new FileAlreadyExistsException("Export replacement was not approved");
                    if(Files.isSymbolicLink(target)||!Files.isRegularFile(target)||Files.size(target)>64_000_000)throw new IOException("Existing export is not a bounded regular file");
                    s.backup=Files.createTempFile(parent,".siren-export-original-",".partial");Files.copy(target,s.backup,StandardCopyOption.REPLACE_EXISTING);s.priorHash=hash(s.backup);
                }
                s.staged=Files.createTempFile(parent,".siren-export-pair-",".partial");
                try(OutputStream out=Files.newOutputStream(s.staged)){for(int at=0;at<s.part.bytes().length;at+=65536){check(cancelled);out.write(s.part.bytes(),at,Math.min(65536,s.part.bytes().length-at));}}
                s.newHash=hash(s.staged);originalUnchanged(s);
            }
            for(Stage s:stages){check(cancelled);originalUnchanged(s);move(s.staged,s.part.target(),s.backup!=null);s.published=true;}
        }catch(IOException|RuntimeException failure){
            // Cancellation may interrupt the worker; restoration must still run.
            boolean interrupted=Thread.interrupted();
            try{List<Stage> reverse=new ArrayList<>(stages);Collections.reverse(reverse);for(Stage s:reverse)if(s.published){
                try{
                    if(Files.isSymbolicLink(s.part.target())||!Files.isRegularFile(s.part.target())||!Arrays.equals(hash(s.part.target()),s.newHash))throw new IOException("Published target changed externally; recovery original retained");
                    if(s.backup==null)Files.delete(s.part.target());else move(s.backup,s.part.target(),true);
                }catch(IOException rollback){s.retainBackup=s.backup!=null;failure.addSuppressed(rollback);}
            }}finally{if(interrupted)Thread.currentThread().interrupt();}
            if(stages.stream().anyMatch(s->s.retainBackup))throw new IOException("Paired export failed; an externally changed target was preserved. Original retained in .siren-export-original-*.partial beside destination",failure);
            throw failure;
        }finally{
            for(Stage s:stages){if(s.staged!=null)Files.deleteIfExists(s.staged);if(s.backup!=null&&!s.retainBackup)Files.deleteIfExists(s.backup);}
        }
    }
}
