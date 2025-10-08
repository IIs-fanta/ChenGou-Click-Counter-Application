# Click Counter Application

## Overview
This is a versatile click counter application built with Python and PyQt5, designed to help users track clicks efficiently with customizable hotkeys and various advanced features.

## Core Features
<img width="427" height="456" alt="截图20251008171006349" src="https://github.com/user-attachments/assets/6b13b3d5-5d7e-428c-be35-5b3097ecf1a4" />

### 1. Customizable Hotkeys
- Support for both keyboard keys and mouse buttons
- Easy configuration through intuitive interface
-防误触设置 to prevent accidental clicks

### 2. Counting Rules
- Customizable increment values (supports decimals)
- Multiple counting modes
- Independent tracking for different actions
<img width="342" height="406" alt="截图20251008171047804" src="https://github.com/user-attachments/assets/ee3e9b15-4e58-4cf9-a21e-a751243ffd3d" />

### 3. Count Display
- Large, clear counter display
- Real-time updates
- Visual feedback for count changes

### 4. Data Viewing and Export
- Export data to CSV format
- Session data management
- Historical data tracking

## Advanced Features

### 1. Goal Progress
- Set target goals
- Visual progress indicators
- Achievement notifications

### 2. Session Management
- Create and switch between multiple sessions
- Session-specific settings
- Session data persistence

### 3. Visual Feedback
- Customizable animation effects
- Sound notifications
- Progress bars and statistics

### 4. Global Hotkeys and Background Operation
- Works in the background
- Global hotkeys for controlling the counter
- System tray integration

### 5. Statistics Panel
- Comprehensive data visualization
- Performance analysis
- Exportable reports

## Installation

1. Install Python 3.7 or higher
2. Install required dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the application:
   ```
   python main.py
   ```

## Usage Guide

### Basic Usage
1. Set your desired hotkeys in the settings
2. Start clicking using your configured hotkeys
3. View your count in real-time on the main interface

### Customization
- Click the "Settings" button to configure hotkeys, increment values, and other options
- Use the "Session" menu to manage different counting sessions
- Access statistics and data export from the main menu

### Advanced Tips
- Use the system tray icon to minimize the application to the background
- Set goals to track your progress over time
- Export your data regularly for backup

## Notes
- Ensure you have the necessary permissions for global hotkey registration
- The application may require administrator privileges on some systems
- For optimal performance, keep the application updated

## Troubleshooting

### Common Issues
- **Hotkeys not working**: Check if other applications are using the same hotkeys
- **Application not responding**: Try restarting the application
- **Data not saving**: Ensure you have write permissions in the application directory

## License
MIT License
