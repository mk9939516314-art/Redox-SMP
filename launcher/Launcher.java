import java.io.*;
import java.net.URI;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.regex.*;
import java.util.zip.*;

/** Runs the official Bedrock Dedicated Server from a Java server container. */
public class Launcher {
    static final String LINKS = "https://net-secondary.web.minecraft-services.net/api/v1.0/download/links";
    static final String AGENT = "Mozilla/5.0 (X11; Linux x86_64) redox-smp-launcher";
    static PrintWriter logFile;

    static synchronized void log(String s) {
        System.out.println(s);
        logFile.println(s);
        logFile.flush();
    }

    public static void main(String[] args) throws Exception {
        logFile = new PrintWriter(new FileWriter("bedrock-launcher.log"));
        try {
            run();
        } catch (Exception e) {
            log("[launcher] ERROR: " + e);
            System.exit(1);
        }
    }

    static void run() throws Exception {
        Path binary = Path.of("bedrock_server");
        if (!Files.exists(binary)) install();
        binary.toFile().setExecutable(true);

        ProcessBuilder pb = new ProcessBuilder("./bedrock_server").redirectErrorStream(true);
        pb.environment().put("LD_LIBRARY_PATH", ".");
        Process server = pb.start();

        Thread input = new Thread(() -> {
            try (BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
                 Writer out = new OutputStreamWriter(server.getOutputStream(), StandardCharsets.UTF_8)) {
                for (String line; (line = in.readLine()) != null; ) {
                    out.write(line + "\n");
                    out.flush();
                }
            } catch (IOException ignored) { }
        });
        input.setDaemon(true);
        input.start();

        try (BufferedReader out = new BufferedReader(new InputStreamReader(server.getInputStream(), StandardCharsets.UTF_8))) {
            for (String line; (line = out.readLine()) != null; ) {
                log(line);
                // The Java egg marks the server "running" when it sees this text.
                if (line.contains("Server started")) log("Done! For help, type \"help\" )! For help, type ");
            }
        }
        int code = server.waitFor();
        log("[launcher] bedrock_server exited with code " + code);
        System.exit(code);
    }

    static void install() throws Exception {
        HttpClient http = HttpClient.newBuilder().followRedirects(HttpClient.Redirect.NORMAL)
                .connectTimeout(Duration.ofSeconds(30)).build();
        log("[launcher] Finding latest Bedrock server...");
        String json = http.send(request(LINKS), HttpResponse.BodyHandlers.ofString()).body();
        Matcher m = Pattern.compile("\"serverBedrockLinux\",\\s*\"downloadUrl\":\\s*\"(https://[^\"]+)\"").matcher(json);
        if (!m.find()) throw new IOException("download link not found");
        log("[launcher] Downloading " + m.group(1));
        Path zip = Path.of("bedrock.zip");
        HttpResponse<Path> res = http.send(request(m.group(1)), HttpResponse.BodyHandlers.ofFile(zip));
        if (res.statusCode() != 200) throw new IOException("download failed: HTTP " + res.statusCode());

        Path old = Path.of("server.properties");
        if (Files.exists(old)) Files.move(old, Path.of("server.properties.java-backup"), StandardCopyOption.REPLACE_EXISTING);

        log("[launcher] Extracting...");
        Path root = Path.of("").toAbsolutePath();
        Path binary = root.resolve("bedrock_server");
        Path partial = root.resolve("bedrock_server.partial");
        try (ZipInputStream in = new ZipInputStream(Files.newInputStream(zip))) {
            for (ZipEntry e; (e = in.getNextEntry()) != null; ) {
                Path target = root.resolve(e.getName()).normalize();
                if (!target.startsWith(root)) throw new IOException("bad zip entry");
                if (e.isDirectory()) { Files.createDirectories(target); continue; }
                Files.createDirectories(target.getParent());
                // The binary is renamed last, so a broken install is retried next start.
                Files.copy(in, target.equals(binary) ? partial : target, StandardCopyOption.REPLACE_EXISTING);
            }
        }
        configure();
        Files.move(partial, binary, StandardCopyOption.REPLACE_EXISTING);
        Files.delete(zip);
        log("[launcher] Installed.");
    }

    static void configure() throws IOException {
        String port = System.getenv().getOrDefault("SERVER_PORT", "25518");
        Map<String, String> wanted = new LinkedHashMap<>();
        wanted.put("server-name", "Redox SMP");
        wanted.put("server-port", port);
        wanted.put("enable-lan-visibility", "false");
        Path file = Path.of("server.properties");
        List<String> lines = new ArrayList<>(Files.readAllLines(file));
        for (Map.Entry<String, String> w : wanted.entrySet()) {
            String entry = w.getKey() + "=" + w.getValue();
            boolean found = false;
            for (int i = 0; i < lines.size(); i++) {
                if (lines.get(i).startsWith(w.getKey() + "=")) { lines.set(i, entry); found = true; }
            }
            if (!found) lines.add(entry);
        }
        Files.write(file, lines);
    }

    static HttpRequest request(String url) {
        return HttpRequest.newBuilder(URI.create(url)).header("User-Agent", AGENT)
                .timeout(Duration.ofMinutes(5)).build();
    }
}
