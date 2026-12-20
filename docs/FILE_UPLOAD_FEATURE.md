# File Upload Feature

## Overview

The Aegis-8645 dashboard now supports two methods for providing log files:

1. **📁 Upload File** - Upload log files directly from your computer
2. **📝 Enter Path** - Enter a file path (local or network)

## Using File Upload

### Step 1: Select Upload Mode

In the dashboard sidebar, you'll see a radio button selector:
- Choose "📁 Upload File" to upload a file
- Choose "📝 Enter Path" to enter a file path

### Step 2: Upload Your Log File

When "Upload File" is selected:

1. Click the "Browse files" button
2. Select a log file from your computer
3. Supported formats:
   - `.log` files
   - `.txt` files
   - `.json` files

### Step 3: Start Monitoring

1. After uploading, you'll see: "✓ Uploaded: filename.log"
2. Click "🚀 Start Monitoring"
3. The workflow will analyze your uploaded file

## How It Works

### File Storage

Uploaded files are temporarily saved to:
```
temp_uploads/
└── your_file.log
```

### Automatic Cleanup

- Files are stored temporarily during analysis
- You can manually clean up old uploads:
  ```bash
  rm -rf temp_uploads/
  ```

### File Size Limits

- Maximum file size: 200 MB (Streamlit default)
- For larger files, use the "Enter Path" method

## Supported Log Formats

### Plain Text Logs
```
2026-02-28 12:00:00 INFO Application started
2026-02-28 12:00:15 ERROR HTTP 500 Internal Server Error
```

### JSON Logs
```json
{"timestamp": "2026-02-28T12:00:00Z", "level": "ERROR", "message": "HTTP 500"}
```

### Mixed Format Logs
The system automatically detects and parses both formats.

## Example Workflow

### 1. Upload a Log File

```
Dashboard Sidebar:
┌─────────────────────────────┐
│ Log File Input Method       │
│ ○ 📁 Upload File           │
│ ○ 📝 Enter Path            │
│                             │
│ [Browse files...]           │
│ ✓ Uploaded: error.log      │
│                             │
│ [🚀 Start Monitoring]      │
└─────────────────────────────┘
```

### 2. View Results

After analysis, you'll see:
- **Detected Error**: The error found in your log
- **Root Cause**: AI-powered analysis
- **Suggested Fix**: Code diff to fix the issue
- **NPU Metrics**: Performance statistics

## Advantages of File Upload

✅ **Easy to Use**: No need to know file paths
✅ **Cross-Platform**: Works on Windows, Mac, Linux
✅ **Secure**: Files are processed locally
✅ **Quick**: Drag and drop support
✅ **Flexible**: Supports multiple file formats

## Advantages of Path Input

✅ **Network Files**: Access files on network drives
✅ **Large Files**: No upload size limits
✅ **Automation**: Can be scripted
✅ **Real-time**: Monitor live log files

## Security Considerations

### File Validation

- Only `.log`, `.txt`, and `.json` files are accepted
- Files are scanned for errors before processing
- Malformed files are rejected with error messages

### Data Privacy

- Files are processed locally (no cloud upload)
- Temporary files are stored in `temp_uploads/`
- No data is sent to external servers
- NPU inference runs on local hardware

### Best Practices

1. **Don't upload sensitive data** without reviewing first
2. **Clean up temp files** periodically
3. **Use path input** for production log monitoring
4. **Limit file sizes** to reasonable amounts (< 50 MB)

## Troubleshooting

### Upload Button Not Appearing

**Issue**: File upload option not visible

**Solution**:
1. Refresh the dashboard (F5)
2. Check that Streamlit is running
3. Clear browser cache

### File Upload Fails

**Issue**: "Upload failed" error

**Solution**:
1. Check file format (must be .log, .txt, or .json)
2. Verify file size (< 200 MB)
3. Ensure file is not corrupted
4. Try using "Enter Path" method instead

### "No errors detected" for Known Error Logs

**Issue**: Uploaded file shows no errors

**Solution**:
1. Verify file contains error patterns (HTTP 500, ERROR, Exception)
2. Check file encoding (should be UTF-8)
3. Review error detection patterns in monitor.py

### Temp Directory Permission Error

**Issue**: Cannot create temp_uploads directory

**Solution**:
```bash
# Create directory manually
mkdir temp_uploads
chmod 755 temp_uploads
```

## API Integration

The file upload feature works seamlessly with the existing API:

```python
# After upload, the file path is passed to the API
response = requests.post(
    "http://localhost:8000/start-monitoring",
    json={"log_path": "temp_uploads/uploaded_file.log"}
)
```

## Future Enhancements

Planned improvements:
- [ ] Drag-and-drop file upload
- [ ] Multiple file upload
- [ ] File preview before analysis
- [ ] Upload history
- [ ] Automatic cleanup of old files
- [ ] Compressed file support (.gz, .zip)
- [ ] Real-time log streaming

## Related Documentation

- [README.md](../README.md) - Main documentation
- [NPU Setup Guide](NPU_SETUP.md) - NPU configuration
- [Dashboard Guide](DASHBOARD_GUIDE.md) - Full dashboard features
