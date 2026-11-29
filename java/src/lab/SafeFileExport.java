package lab;

import java.io.*;
import java.nio.file.*;
import java.util.function.BooleanSupplier;

/** Complete a private sibling file before publishing; preserve the destination on failure. */
final class SafeFileExport {
    private static void check(BooleanSupplier cancelled)throws InterruptedIOException {
        if(cancelled.getAsBoolean()||Thread.currentThread().isInterrupted())throw new InterruptedIOException("Export cancelled");
    }
    static void copy(Path source,Path destination,boolean replaceApproved,BooleanSupplier cancelled)throws IOException {
        check(cancelled);
        Path target=destination.toAbsolutePath().normalize(),parent=target.getParent();
        if(!Files.isRegularFile(source)||parent==null||!Files.isDirectory(parent))throw new IOException("Export source or destination directory unavailable");
        if(Files.exists(target)&&Files.isSameFile(source,target))throw new IOException("Source file is protected");
        if(!replaceApproved&&Files.exists(target))throw new FileAlreadyExistsException(target.getFileName().toString());
        long expected=Files.size(source);Path temporary=Files.createTempFile(parent,".siren-export-",".partial");
        try {
            long copied=0;
            try(InputStream input=Files.newInputStream(source);OutputStream output=Files.newOutputStream(temporary)){
                byte[] block=new byte[65536];int count;
                while((count=input.read(block))!=-1){check(cancelled);output.write(block,0,count);copied+=count;}
            }
            check(cancelled);
            if(copied!=expected)throw new IOException("Export source length changed; destination preserved");
            if(replaceApproved){
                try{Files.move(temporary,target,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}
                catch(AtomicMoveNotSupportedException unsupported){Files.move(temporary,target,StandardCopyOption.REPLACE_EXISTING);}
            }else Files.move(temporary,target); // Never replace a file created after the chooser closed.
        }finally{Files.deleteIfExists(temporary);}
    }
}
