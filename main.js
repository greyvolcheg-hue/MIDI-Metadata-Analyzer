const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');

let mainWindow;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 900,
    height: 700,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    },
    icon: path.join(__dirname, 'icon.ico')
  });

  mainWindow.loadFile('index.html');

  // Uncomment for debugging
  // mainWindow.webContents.openDevTools();

  mainWindow.on('closed', function () {
    mainWindow = null;
  });
}

app.whenReady().then(createWindow);

app.on('window-all-closed', function () {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', function () {
  if (mainWindow === null) {
    createWindow();
  }
});

// Handle file selection
ipcMain.handle('select-file', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openFile'],
    filters: [
      { name: 'MIDI Files', extensions: ['mid', 'midi'] },
      { name: 'All Files', extensions: ['*'] }
    ]
  });

  if (!result.canceled && result.filePaths.length > 0) {
    return result.filePaths[0];
  }

  return null;
});

// Handle MIDI analysis
ipcMain.handle('analyze-midi', async (event, filePath) => {
  return new Promise((resolve, reject) => {
    // Check if running in production (bundled) or development
    const isDev = !app.isPackaged;

    let analyzerPath;
    let pythonProcess;

    if (isDev) {
      // Development: use Python script
      const pythonCommand = process.platform === 'win32' ? 'python' : 'python3';
      analyzerPath = path.join(__dirname, 'analyzer.py');
      pythonProcess = spawn(pythonCommand, [analyzerPath, filePath]);
    } else {
      // Production: use bundled executable
      analyzerPath = path.join(process.resourcesPath, 'midi_analyzer.exe');
      pythonProcess = spawn(analyzerPath, [filePath]);
    }

    let outputData = '';
    let errorData = '';

    pythonProcess.stdout.on('data', (data) => {
      outputData += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
      errorData += data.toString();
    });

    pythonProcess.on('close', (code) => {
      if (code !== 0) {
        reject({
          error: true,
          message: `Python Error (Exit Code ${code}):\n${errorData}\n\nOutput:\n${outputData}`,
          code: code
        });
      } else {
        // Extract the prompt from output
        const lines = outputData.split('\n');
        let promptStartIndex = -1;

        // Find where the prompt starts (after "ANALYSIS COMPLETE")
        for (let i = 0; i < lines.length; i++) {
          if (lines[i].includes('ANALYSIS COMPLETE')) {
            promptStartIndex = i + 1;
            break;
          }
        }

        let prompt = '';
        if (promptStartIndex > 0) {
          // Skip the separator line and get the prompt
          for (let i = promptStartIndex + 1; i < lines.length; i++) {
            if (lines[i].includes('Raw analysis data saved')) {
              break;
            }
            prompt += lines[i] + '\n';
          }
        } else {
          prompt = outputData;
        }

        // Try to read the JSON analysis file
        const jsonPath = path.join(__dirname, 'analysis_output.json');
        let analysisData = null;

        try {
          if (fs.existsSync(jsonPath)) {
            const jsonContent = fs.readFileSync(jsonPath, 'utf8');
            analysisData = JSON.parse(jsonContent);
          }
        } catch (e) {
          console.error('Error reading analysis JSON:', e);
        }

        resolve({
          error: false,
          prompt: prompt.trim(),
          analysisData: analysisData
        });
      }
    });

    pythonProcess.on('error', (error) => {
      reject({
        error: true,
        message: `Failed to start Python process: ${error.message}\n\nDetails:\n- Python command tried: ${pythonCommand}\n- Analyzer path: ${analyzerPath}\n\nPlease ensure:\n1. Python 3 is installed\n2. Python is added to system PATH\n3. Try running in command prompt: ${pythonCommand} --version`
      });
    });
  });
});
