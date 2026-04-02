package com.example.prep;

import org.springframework.web.bind.annotation.*;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.TimeUnit;

@RestController
@RequestMapping("/api")
public class RagController {

    @PostMapping("/ask")
    public Map<String, String> ask(@RequestBody Map<String, String> request) {
        String question = request.get("question");

        // Validation
        if (question == null || question.trim().isEmpty()) {
            return errorResponse("Question cannot be empty");
        }

        try {
            String answer = queryRag(question);
            Map<String, String> response = new HashMap<>();
            response.put("answer", answer);
            return response;
        } catch (Exception e) {
            return errorResponse(e.getMessage());
        }
    }

    @PostMapping("/refresh")
    public Map<String, String> refresh() {
        try {
            String message = refreshDatastore();
            Map<String, String> response = new HashMap<>();
            response.put("message", message);
            return response;
        } catch (Exception e) {
            return errorResponse(e.getMessage());
        }
    }

    private String queryRag(String question) throws Exception {
        // Resolve project root and RAG directory
        String projectRoot = System.getProperty("user.dir");
        String ragDir = projectRoot + "/rag";
        String queryScriptPath = ragDir + "/query.py";

        // Determine Python executable path
        String pythonPath = resolvePythonPath(ragDir);

        // Create ProcessBuilder
        ProcessBuilder pb = new ProcessBuilder(pythonPath, queryScriptPath, question);
        pb.directory(new File(ragDir));

        // Forward ANTHROPIC_API_KEY from environment
        String apiKey = System.getenv("ANTHROPIC_API_KEY");
        if (apiKey != null) {
            pb.environment().put("ANTHROPIC_API_KEY", apiKey);
        }

        // Separate stderr from stdout
        pb.redirectErrorStream(false);

        // Start process
        Process process = pb.start();

        // Read stdout
        String answer = readStream(process.getInputStream());

        // Set timeout and wait
        boolean completed = process.waitFor(30, TimeUnit.SECONDS);

        if (!completed) {
            process.destroy();
            throw new Exception("Python script timed out after 30 seconds");
        }

        int exitCode = process.exitValue();
        if (exitCode != 0) {
            String stderr = readStream(process.getErrorStream());
            throw new Exception("Python script failed with exit code " + exitCode + ": " + stderr);
        }

        return answer.trim();
    }

    private String refreshDatastore() throws Exception {
        // Resolve project root and RAG directory
        String projectRoot = System.getProperty("user.dir");
        String ragDir = projectRoot + "/rag";
        String ingestScriptPath = ragDir + "/ingest.py";

        // Determine Python executable path
        String pythonPath = resolvePythonPath(ragDir);

        // Create ProcessBuilder with --force flag
        ProcessBuilder pb = new ProcessBuilder(pythonPath, ingestScriptPath, "--force");
        pb.directory(new File(ragDir));

        // Forward ANTHROPIC_API_KEY from environment
        String apiKey = System.getenv("ANTHROPIC_API_KEY");
        if (apiKey != null) {
            pb.environment().put("ANTHROPIC_API_KEY", apiKey);
        }

        // Separate stderr from stdout
        pb.redirectErrorStream(false);

        // Start process
        Process process = pb.start();

        // Read stdout
        String output = readStream(process.getInputStream());

        // Set timeout and wait
        boolean completed = process.waitFor(60, TimeUnit.SECONDS);

        if (!completed) {
            process.destroy();
            throw new Exception("Ingestion timed out after 60 seconds");
        }

        int exitCode = process.exitValue();
        if (exitCode != 0) {
            String stderr = readStream(process.getErrorStream());
            throw new Exception("Ingestion failed with exit code " + exitCode + ": " + stderr);
        }

        return output.trim();
    }

    private String resolvePythonPath(String ragDir) throws Exception {
        // Try venv Python first (macOS/Linux)
        String venvPython = ragDir + "/.venv/bin/python";
        if (Files.exists(Paths.get(venvPython))) {
            return venvPython;
        }

        // Try venv Python on Windows
        String venvPythonWindows = ragDir + "\\.venv\\Scripts\\python.exe";
        if (Files.exists(Paths.get(venvPythonWindows))) {
            return venvPythonWindows;
        }

        // Fall back to system Python
        String[] pythonCandidates = { "python3", "python" };
        for (String candidate : pythonCandidates) {
            try {
                Process testProcess = Runtime.getRuntime().exec(new String[] { candidate, "--version" });
                testProcess.waitFor(2, TimeUnit.SECONDS);
                if (testProcess.exitValue() == 0) {
                    return candidate;
                }
            } catch (Exception e) {
                // Continue to next candidate
            }
        }

        throw new Exception(
            "Could not find Python executable. Expected: " + venvPython +
            " or system python3/python. Please ensure RAG venv is set up or Python is installed."
        );
    }

    private String readStream(InputStream stream) throws IOException {
        StringBuilder sb = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(stream))) {
            String line;
            while ((line = reader.readLine()) != null) {
                if (sb.length() > 0) {
                    sb.append("\n");
                }
                sb.append(line);
            }
        }
        return sb.toString();
    }

    private Map<String, String> errorResponse(String error) {
        Map<String, String> response = new HashMap<>();
        response.put("error", error);
        return response;
    }
}
