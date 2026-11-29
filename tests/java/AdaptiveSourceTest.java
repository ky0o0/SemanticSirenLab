package lab;
import java.nio.file.*;
import java.security.*;
import java.util.*;
/** A cached score sequence must never be paired with another recording. */
public final class AdaptiveSourceTest {
    public static void main(String[] args)throws Exception{
        Path output=Path.of(args[0]);Files.createDirectories(output);Path source=output.resolve("identity.fixture");Files.write(source,new byte[]{1,2,3});String hash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(source)));var metadata=Map.of("environment_sha256",hash);
        AdaptiveRenderFixture.verifySource(metadata,"environment_sha256",source);
        Files.write(source,new byte[]{1,2,4});reject(metadata,source);reject(Map.of(),source);
        Files.writeString(output.resolve("source-identity.json"),Json.pretty(Map.of("passed",true,"checks",List.of("matching bytes accepted","same-length different bytes rejected before rendering","missing saved identity rejected"),"new_inference_calls",0)));
        System.out.println("PASS 3 cached-source identity checks");
    }
    static void reject(Map<?,?> data,Path file)throws Exception{try{AdaptiveRenderFixture.verifySource(data,"environment_sha256",file);}catch(IllegalArgumentException expected){return;}throw new AssertionError("Mismatched source accepted");}
}
