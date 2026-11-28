package lab;
import java.io.*;
import java.nio.channels.*;
import java.nio.file.*;
import java.util.*;

/** Own transient imports only. File locks protect other live sessions; no recursive deletion. */
final class DetectionCache implements AutoCloseable {
    private static final String POLICY="SemanticSirenLab transient import cache v1; original files are never stored here by this class.\n";
    private static final String UUID_PATTERN="[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}";
    private final Path folder;private final Set<Path> owned=new HashSet<>();private final FileChannel channel;private final FileLock lock;private boolean closed;
    DetectionCache(Path root)throws IOException{
        Path base=root.toAbsolutePath().normalize().resolve(".runtime/detection-cache");Files.createDirectories(base);
        if(Files.isSymbolicLink(base)||!base.toRealPath().startsWith(root.toRealPath()))throw new IOException("Cache must stay inside this project");
        cleanStale(base);
        folder=base.resolve(UUID.randomUUID().toString());Files.createDirectory(folder);Files.writeString(folder.resolve("cache-policy.txt"),POLICY,StandardOpenOption.CREATE_NEW);
        channel=FileChannel.open(folder.resolve("owner.lock"),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);lock=channel.lock();
    }
    synchronized Path allocate(){if(closed)throw new IllegalStateException("Import cache is closed");Path path=folder.resolve(UUID.randomUUID()+".wav");owned.add(path);return path;}
    synchronized boolean discard(Path file){
        if(file==null||!owned.contains(file))return false;
        if(!file.getParent().equals(folder)||!file.getFileName().toString().matches(UUID_PATTERN+"\\.wav")||Files.isSymbolicLink(file))return false;
        try{Files.deleteIfExists(file);owned.remove(file);return true;}catch(IOException locked){return false;}
    }
    synchronized int pendingFiles(){return owned.size();}
    @Override public synchronized void close(){if(closed)return;closed=true;for(Path file:List.copyOf(owned))discard(file);try{lock.release();}catch(IOException ignored){}try{channel.close();}catch(IOException ignored){}if(owned.isEmpty())removeEmptySession(folder);}
    private static void cleanStale(Path base)throws IOException{
        try(var stream=Files.list(base)){
            for(Path dir:stream.limit(100).toList()){
                if(!dir.getFileName().toString().matches(UUID_PATTERN)||!Files.isDirectory(dir,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(dir)||!dir.toRealPath().getParent().equals(base.toRealPath()))continue;
                Path policy=dir.resolve("cache-policy.txt"),owner=dir.resolve("owner.lock");
                if(!Files.isRegularFile(policy,LinkOption.NOFOLLOW_LINKS)||Files.size(policy)>512||!Files.readString(policy).equals(POLICY)||!Files.isRegularFile(owner,LinkOption.NOFOLLOW_LINKS))continue;
                boolean safe;
                try(var files=Files.list(dir)){safe=files.allMatch(f->Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS)&&!Files.isSymbolicLink(f)&&(f.getFileName().toString().matches(UUID_PATTERN+"\\.wav")||Set.of("cache-policy.txt","owner.lock").contains(f.getFileName().toString())));}
                if(!safe)continue;
                try(FileChannel channel=FileChannel.open(owner,StandardOpenOption.WRITE)){
                    FileLock acquired;try{acquired=channel.tryLock();}catch(OverlappingFileLockException active){continue;}if(acquired==null)continue;
                    try(acquired;var files=Files.list(dir)){for(Path file:files.filter(p->p.getFileName().toString().endsWith(".wav")).toList())Files.deleteIfExists(file);}
                }catch(IOException activeOrLocked){continue;}
                removeEmptySession(dir);
            }
        }
    }
    private static void removeEmptySession(Path folder){
        try(var children=Files.list(folder)){
            if(children.anyMatch(p->!Set.of("owner.lock","cache-policy.txt").contains(p.getFileName().toString())))return;
        }catch(IOException ignored){return;}
        try{Files.deleteIfExists(folder.resolve("owner.lock"));Files.deleteIfExists(folder.resolve("cache-policy.txt"));Files.deleteIfExists(folder);}catch(IOException locked){/* A subsequent startup retries only this marked, unlocked session. */}
    }
}
