import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import threading
import time
import random
import csv
from datetime import datetime
from collections import deque
import numpy as np
from PIL import Image, ImageTk, ImageDraw
import requests
from io import BytesIO
import os
import sys

# For sound on different platforms
try:
    import winsound  # Windows
    SOUND_AVAILABLE = True
except ImportError:
    try:
        from playsound import playsound  # Cross-platform
        SOUND_AVAILABLE = True
    except ImportError:
        SOUND_AVAILABLE = False

# ============= COMPILER PIPELINE CLASSES =============

class LexicalAnalyzer:
    """Lexical Analysis - Tokenizes incoming data"""
    def __init__(self):
        self.raw_tokens = []
        self.token_count = 0
    
    def tokenize(self, timestamp, value):
        self.token_count += 1
        token = {
            'token_id': self.token_count,
            'timestamp': timestamp,
            'value': value,
            'raw': value,
            'valid': True,
            'token_type': 'RADIATION_VALUE'
        }
        self.raw_tokens.append(token)
        return token

class SyntaxAnalyzer:
    """Syntax Analysis - Validates data and detects outliers"""
    def __init__(self, max_threshold=500):
        self.max_threshold = max_threshold
        self.errors = []
        self.previous_values = []
    
    def validate(self, token):
        syntax_tree = {'token': token, 'errors': [], 'warnings': []}
        
        # Remove invalid values (negative, extremely high spikes)
        if token['value'] < 0 or token['value'] > self.max_threshold:
            token['valid'] = False
            syntax_tree['errors'].append(f'Invalid value: {token["value"]} (out of range)')
            return token, syntax_tree
        
        # Detect outliers (sudden spikes > 100 from previous average)
        if self.previous_values:
            avg = np.mean(self.previous_values[-5:]) if len(self.previous_values) >= 5 else np.mean(self.previous_values)
            if abs(token['value'] - avg) > 150:
                token['outlier'] = True
                token['valid'] = False
                syntax_tree['warnings'].append(f'Outlier detected: {token["value"]} (deviation: {abs(token["value"] - avg):.1f})')
            else:
                token['outlier'] = False
        else:
            token['outlier'] = False
        
        token['valid'] = True
        return token, syntax_tree
    
    def update_history(self, value):
        self.previous_values.append(value)
        if len(self.previous_values) > 20:
            self.previous_values.pop(0)

class SemanticAnalyzer:
    """Semantic Analysis - Classifies radiation levels and adds context"""
    def __init__(self):
        self.semantic_rules = {
            'LOW': {'range': (0, 100), 'action': 'Safe for general population', 'color': '#00ff00'},
            'MODERATE': {'range': (100, 200), 'action': 'Maintain safe distance', 'color': '#ffff00'},
            'HIGH': {'range': (200, 500), 'action': 'Immediate evacuation recommended', 'color': '#ff0000'}
        }
    
    def classify(self, value):
        if value <= 100:
            level = 'LOW'
        elif value <= 200:
            level = 'MODERATE'
        else:
            level = 'HIGH'
        
        return {
            'level': level,
            'color': self.semantic_rules[level]['color'],
            'action': self.semantic_rules[level]['action'],
            'status': 'Safe' if level == 'LOW' else 'Caution' if level == 'MODERATE' else 'Danger'
        }

class Optimizer:
    """Optimization - Applies smoothing and noise reduction"""
    def __init__(self, window_size=5):
        self.window_size = window_size
        self.values = []
        self.optimization_log = []
    
    def smooth(self, value):
        self.values.append(value)
        if len(self.values) > self.window_size:
            self.values.pop(0)
        
        # Moving average filter
        smoothed = np.mean(self.values)
        
        # Remove noise spikes
        noise_removed = False
        if len(self.values) >= 2:
            if abs(value - self.values[-2]) > 100:
                smoothed = self.values[-2]
                noise_removed = True
        
        self.optimization_log.append({
            'original': value,
            'smoothed': smoothed,
            'noise_removed': noise_removed
        })
        
        return smoothed

class CodeGenerator:
    """Code Generation - Produces final interpreted output"""
    def generate_output(self, raw_value, validated_value, semantic_result, optimized_value):
        return {
            'final_value': optimized_value,
            'radiation_level': semantic_result['level'],
            'safety_status': semantic_result['status'],
            'recommended_action': semantic_result['action'],
            'raw_value': raw_value,
            'validated_value': validated_value,
            'optimized_value': optimized_value,
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'date': datetime.now().strftime('%Y-%m-%d')
        }

class SourceEstimator:
    """Estimates radiation source based on patterns"""
    def __init__(self):
        self.pattern_history = []
    
    def estimate(self, recent_values):
        if not recent_values:
            return "Unknown", "Low"
        
        last_few = recent_values[-10:]
        avg = np.mean(last_few) if last_few else 0
        spikes = sum(1 for i in range(1, len(last_few)) if abs(last_few[i] - last_few[i-1]) > 80)
        
        if spikes > 3:
            return "Mobile Device / Cell Tower", "High"
        elif avg > 180:
            return "WiFi Router / Microwave", "High"
        elif avg > 100:
            return "Background Electronics / Power Lines", "Medium"
        else:
            return "Natural Background Radiation", "Low"

# ============= COMPILER STAGE VISUALIZER =============

class CompilerStageVisualizer:
    """Enhanced visual representation of compiler stages"""
    
    def __init__(self, parent, title, icon, color):
        self.frame = tk.Frame(parent, bg='#2c3e50', relief='raised', bd=2, height=200)
        self.frame.pack_propagate(False)
        
        # Header with icon and title
        header = tk.Frame(self.frame, bg=color, height=40)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(header, text=icon, font=('Arial', 20), bg=color, fg='white').pack(side='left', padx=10)
        tk.Label(header, text=title, font=('Arial', 12, 'bold'), bg=color, fg='white').pack(side='left', padx=5)
        
        # Content area with flow representation
        self.content = tk.Frame(self.frame, bg='#34495e')
        self.content.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Canvas for visual representation
        self.canvas = tk.Canvas(self.content, bg='#34495e', height=120, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        
        # Status indicator
        self.status = tk.Label(self.frame, text="● Waiting", font=('Arial', 8),
                               bg='#2c3e50', fg='#ffa500')
        self.status.pack(side='bottom', pady=5)
        
        # Store data
        self.current_value = None
        self.color = color
        
    def update_display(self, data):
        """Update the visual representation"""
        self.canvas.delete("all")
        self.current_value = data
        self.draw_flow_diagram()
        self.status.config(text="● Active", fg='#00ff00')
        
    def draw_flow_diagram(self):
        """Draw visual flow diagram for the compiler stage"""
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        
        if width <= 1:  # Not yet rendered
            width = 200
            height = 100
            
        # Draw main flow box
        box_width = width - 40
        box_height = height - 40
        x1 = 20
        y1 = 20
        
        # Rounded rectangle effect
        self.canvas.create_rectangle(x1, y1, x1 + box_width, y1 + box_height,
                                     fill=self.color, outline='white', width=2)
        
        # Add animated arrow
        self.canvas.create_line(x1 + box_width - 30, y1 + box_height//2,
                               x1 + box_width - 10, y1 + box_height//2,
                               fill='white', width=2, arrow=tk.LAST)
        
        # Add text content
        if self.current_value:
            text = str(self.current_value)[:30]
            self.canvas.create_text(x1 + box_width//2, y1 + box_height//2,
                                   text=text, fill='white', font=('Arial', 10, 'bold'),
                                   width=box_width - 20)

# ============= MAIN APPLICATION =============

class RadiationMonitoringSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("🚨 Smart Radiation Monitor - Enhanced Edition 🚨")
        self.root.geometry("1600x900")
        self.root.configure(bg='#1a1f2e')
        
        # Initialize components
        self.lexical = LexicalAnalyzer()
        self.syntax = SyntaxAnalyzer()
        self.semantic = SemanticAnalyzer()
        self.optimizer = Optimizer()
        self.generator = CodeGenerator()
        self.source_estimator = SourceEstimator()
        
        # Data storage
        self.raw_values = deque(maxlen=100)
        self.validated_values = deque(maxlen=100)
        self.optimized_values = deque(maxlen=100)
        self.timestamps = deque(maxlen=100)
        self.history = deque(maxlen=50)
        
        # Compiler stage data
        self.compiler_stage_data = []
        
        # Control flags
        self.running = True
        self.data_source = None
        self.delay = 0.5
        self.audio_muted = False
        self.last_alert_time = 0
        
        # Location data for map
        self.dehradun_locations = [
            "Clock Tower", "Rajpur Road", "Clement Town", "Mussoorie Road",
            "Saharanpur Road", "EC Road", "Dharampur", "Ballupur",
            "Ajabpur", "Patel Nagar", "GMS Road", "Karanpur"
        ]
        
        # Setup UI
        self.setup_ui()
        
        # Start data streaming
        self.start_data_stream()
    
    def setup_ui(self):
        """Create the main UI layout"""
        # Main container
        main_frame = tk.Frame(self.root, bg='#1a1f2e')
        main_frame.pack(fill='both', expand=True)
        
        # Sidebar Navigation
        sidebar = tk.Frame(main_frame, width=260, bg='#16213e', relief='raised', bd=2)
        sidebar.pack(side='left', fill='y', padx=(10,0), pady=10)
        sidebar.pack_propagate(False)
        
        # App Title
        title_frame = tk.Frame(sidebar, bg='#16213e')
        title_frame.pack(fill='x', pady=20)
        
        tk.Label(title_frame, text="📡 EMR Monitor", 
                font=('Arial', 20, 'bold'), bg='#16213e', fg='#00d8ff').pack()
        tk.Label(title_frame, text="Enhanced Edition", 
                font=('Arial', 12), bg='#16213e', fg='#ecf0f1').pack()
        
        tk.Frame(sidebar, height=2, bg='#533483').pack(fill='x', padx=20, pady=10)
        
        # Navigation Buttons
        nav_buttons = [
            ('📊 Dashboard', 'dashboard'),
            ('🗺️ Radiation Map', 'map'),
            ('⚙️ Compiler Pipeline', 'compiler'),
            ('📜 History & Logs', 'history')
        ]
        
        for text, view in nav_buttons:
            btn = tk.Button(sidebar, text=text, command=lambda v=view: self.switch_view(v),
                           font=('Arial', 14, 'bold'), bg='#0f3460', fg='white',
                           relief='flat', pady=12, padx=20, anchor='w',
                           activebackground='#1f5f8b', activeforeground='white')
            btn.pack(fill='x', padx=15, pady=5)
        
        # Status section
        status_frame = tk.Frame(sidebar, bg='#16213e')
        status_frame.pack(side='bottom', fill='x', pady=20)
        
        self.status_indicator = tk.Canvas(status_frame, width=20, height=20, 
                                          bg='#16213e', highlightthickness=0)
        self.status_indicator.pack(side='left', padx=20)
        self.status_indicator.create_oval(5, 5, 15, 15, fill='#00ff00', tags='indicator')
        
        tk.Label(status_frame, text="Active Monitoring", font=('Arial', 10), 
                bg='#16213e', fg='#ecf0f1').pack(side='left')
        
        # Mute/Unmute button
        self.mute_btn = tk.Button(status_frame, text="🔊 Mute", command=self.toggle_mute,
                                  bg='#0f3460', fg='white', font=('Arial', 9),
                                  relief='flat')
        self.mute_btn.pack(side='right', padx=10)
        
        # Main content area
        self.content_frame = tk.Frame(main_frame, bg='#1a1f2e')
        self.content_frame.pack(side='right', fill='both', expand=True, padx=10, pady=10)
        
        # Initialize views
        self.setup_dashboard()
        self.setup_map_view()
        self.setup_compiler_view()
        self.setup_history_view()
        
        # Show default view
        self.current_view = None
        self.switch_view('dashboard')
        
        # Load real map
        self.load_real_map()
    
    def setup_dashboard(self):
        """Setup main dashboard interface"""
        self.dashboard_container = tk.Frame(self.content_frame, bg='#1a1f2e')
        
        # Create two columns
        left_col = tk.Frame(self.dashboard_container, bg='#2c3e50', relief='raised', bd=2)
        left_col.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        
        right_col = tk.Frame(self.dashboard_container, bg='#2c3e50', relief='raised', bd=2)
        right_col.pack(side='right', fill='both', expand=True, padx=10, pady=10)
        
        # Left column - Live Display
        self.value_label = tk.Label(left_col, text="Current Radiation: --", 
                                    font=('Arial', 28, 'bold'), bg='#34495e', fg='white')
        self.value_label.pack(pady=20, padx=20)
        
        # Enhanced stats frame
        stats_frame = tk.LabelFrame(left_col, text="Real-time Statistics", 
                                   bg='#34495e', fg='white', font=('Arial', 12, 'bold'))
        stats_frame.pack(pady=10, fill='x', padx=20)
        
        stats_inner = tk.Frame(stats_frame, bg='#34495e')
        stats_inner.pack(pady=10)
        
        # Average EMR
        avg_frame = tk.Frame(stats_inner, bg='#34495e')
        avg_frame.pack(side='left', padx=20)
        tk.Label(avg_frame, text="📊 Average EMR", font=('Arial', 10), 
                bg='#34495e', fg='#ecf0f1').pack()
        self.avg_label = tk.Label(avg_frame, text="--", font=('Arial', 16, 'bold'), 
                                 bg='#34495e', fg='#00d8ff')
        self.avg_label.pack()
        
        # Peak EMR
        peak_frame = tk.Frame(stats_inner, bg='#34495e')
        peak_frame.pack(side='left', padx=20)
        tk.Label(peak_frame, text="📈 Peak EMR", font=('Arial', 10), 
                bg='#34495e', fg='#ecf0f1').pack()
        self.peak_label = tk.Label(peak_frame, text="--", font=('Arial', 16, 'bold'), 
                                  bg='#34495e', fg='#ff6b6b')
        self.peak_label.pack()
        
        # Trend EMR
        trend_frame = tk.Frame(stats_inner, bg='#34495e')
        trend_frame.pack(side='left', padx=20)
        tk.Label(trend_frame, text="🔄 Trend EMR", font=('Arial', 10), 
                bg='#34495e', fg='#ecf0f1').pack()
        self.trend_label = tk.Label(trend_frame, text="--", font=('Arial', 16, 'bold'), 
                                   bg='#34495e', fg='#ffff00')
        self.trend_label.pack()
        
        # Radiation level display
        self.level_frame = tk.Frame(left_col, bg='#34495e')
        self.level_frame.pack(pady=10)
        
        self.level_label = tk.Label(self.level_frame, text="Level: --", 
                                    font=('Arial', 18, 'bold'), bg='#34495e', fg='white')
        self.level_label.pack(side='left', padx=5)
        
        self.status_label = tk.Label(self.level_frame, text="Status: --", 
                                     font=('Arial', 18), bg='#34495e', fg='white')
        self.status_label.pack(side='left', padx=5)
        
        # Signal strength bar
        signal_frame = tk.LabelFrame(left_col, text="Signal Strength", bg='#34495e', fg='white')
        signal_frame.pack(pady=10, fill='x', padx=20)
        
        self.signal_canvas = tk.Canvas(signal_frame, width=300, height=40, 
                                       bg='#2c3e50', highlightthickness=0)
        self.signal_canvas.pack(pady=10, padx=10)
        
        # Alerts
        self.alert_label = tk.Label(left_col, text="", font=('Arial', 12, 'bold'), 
                                    bg='#34495e', fg='red')
        self.alert_label.pack(pady=10)
        
        # Source estimation
        source_frame = tk.LabelFrame(left_col, text="Source Estimation", 
                                     bg='#34495e', fg='white')
        source_frame.pack(pady=10, fill='x', padx=20)
        
        self.source_label = tk.Label(source_frame, text="Source: --", 
                                     font=('Arial', 12), bg='#34495e', fg='white')
        self.source_label.pack(pady=5, padx=10, anchor='w')
        
        self.confidence_label = tk.Label(source_frame, text="Confidence: --", 
                                         font=('Arial', 12), bg='#34495e', fg='white')
        self.confidence_label.pack(pady=5, padx=10, anchor='w')
        
        # Control buttons
        control_frame = tk.Frame(left_col, bg='#34495e')
        control_frame.pack(pady=20)
        
        tk.Button(control_frame, text="📁 Load File", command=self.load_file, 
                  bg='#3498db', fg='white', padx=20, font=('Arial', 10, 'bold')).pack(side='left', padx=5)
        tk.Button(control_frame, text="⏹️ Stop", command=self.stop_stream, 
                  bg='#e74c3c', fg='white', padx=20, font=('Arial', 10, 'bold')).pack(side='left', padx=5)
        tk.Button(control_frame, text="🔄 Restart", command=self.restart_stream, 
                  bg='#2ecc71', fg='white', padx=20, font=('Arial', 10, 'bold')).pack(side='left', padx=5)
        
        # Right column - Graph
        self.fig, self.ax = plt.subplots(figsize=(8, 5), facecolor='#2c3e50')
        self.ax.set_facecolor('#34495e')
        self.canvas = FigureCanvasTkAgg(self.fig, master=right_col)
        self.canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        
        # Graph styling
        self.ax.set_xlabel('Time (samples)', color='white')
        self.ax.set_ylabel('Radiation Value', color='white')
        self.ax.set_title('Real-time Radiation Monitoring', color='white', fontsize=14)
        self.ax.tick_params(colors='white')
        self.ax.grid(True, alpha=0.3)
    
    def setup_map_view(self):
        """Setup map visualization"""
        self.map_container = tk.Frame(self.content_frame, bg='#1a1f2e')
        
        # Create frame for map controls
        control_frame = tk.Frame(self.map_container, bg='#1a1f2e')
        control_frame.pack(fill='x', padx=20, pady=5)
        
        tk.Label(control_frame, text="Radiation Map - Dehradun", 
                font=('Arial', 14, 'bold'), bg='#1a1f2e', fg='white').pack(side='left')
        
        tk.Button(control_frame, text="🔄 Refresh Map", command=self.refresh_map,
                 bg='#3498db', fg='white', padx=10).pack(side='right')
        
        # Create canvas with scrollbars
        map_frame = tk.Frame(self.map_container, bg='#2c3e50')
        map_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        self.map_canvas = tk.Canvas(map_frame, bg='#2c3e50', width=1100, height=700)
        scrollbar_y = tk.Scrollbar(map_frame, orient='vertical', command=self.map_canvas.yview)
        scrollbar_x = tk.Scrollbar(map_frame, orient='horizontal', command=self.map_canvas.xview)
        
        self.map_canvas.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.map_canvas.grid(row=0, column=0, sticky='nsew')
        scrollbar_y.grid(row=0, column=1, sticky='ns')
        scrollbar_x.grid(row=1, column=0, sticky='ew')
        
        map_frame.grid_rowconfigure(0, weight=1)
        map_frame.grid_columnconfigure(0, weight=1)
        
        # Location markers storage
        self.location_markers = {}
        self.location_values = {}
        self.overlay_circles = []
        
        # Legend
        legend_frame = tk.Frame(self.map_container, bg='#1a1f2e')
        legend_frame.pack(pady=10)
        
        tk.Label(legend_frame, text="Radiation Intensity:", font=('Arial', 12, 'bold'), 
                bg='#1a1f2e', fg='white').pack(side='left', padx=10)
        
        for level, color in [('LOW', '#00ff00'), ('MODERATE', '#ffff00'), ('HIGH', '#ff0000')]:
            frame = tk.Frame(legend_frame, bg=color, width=20, height=20, relief='ridge', bd=1)
            frame.pack(side='left', padx=5)
            tk.Label(legend_frame, text=level, font=('Arial', 9), 
                    bg='#1a1f2e', fg='white').pack(side='left', padx=2)
    
    def draw_dehradun_map(self):
        """Draw stylized map of Dehradun"""
        # Draw river
        self.map_canvas.create_line(200, 400, 300, 450, 400, 420, 500, 450, 
                                    fill='#3498db', width=3)
        
        # Draw mountains
        self.map_canvas.create_polygon(100, 200, 300, 100, 500, 150, 700, 120, 900, 180, 
                                       850, 250, 700, 220, 500, 200, 300, 250, 100, 280,
                                       fill='#27ae60', outline='#2c3e50', width=2)
        
        # Draw city area
        self.map_canvas.create_rectangle(300, 300, 800, 550, fill='#e67e22', outline='#2c3e50', width=2)
        
        # Add location markers
        locations = [
            ("Clock Tower", 400, 400), ("Rajpur Road", 500, 350), 
            ("Clement Town", 650, 450), ("Mussoorie Road", 350, 320),
            ("Saharanpur Road", 750, 380), ("EC Road", 450, 480),
            ("Dharampur", 550, 520), ("Ballupur", 600, 400),
            ("Patel Nagar", 700, 420), ("GMS Road", 500, 380)
        ]
        
        for name, x, y in locations:
            marker = self.map_canvas.create_oval(x-8, y-8, x+8, y+8, 
                                                 fill='#3498db', outline='white', width=2)
            self.map_canvas.create_text(x, y-15, text=name, fill='white', 
                                        font=('Arial', 9, 'bold'))
            self.location_markers[name] = marker
            self.location_values[name] = 0
        
        # Add title
        self.map_canvas.create_text(550, 50, text="Dehradun Radiation Map", 
                                    fill='white', font=('Arial', 18, 'bold'))
    
    def load_real_map(self):
        """Load real map from OpenStreetMap"""
        try:
            # Use OpenStreetMap static map for Dehradun
            url = "https://staticmap.openstreetmap.de/staticmap.php?center=30.3165,78.0322&zoom=12&size=800x600&maptype=mapnik"
            
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                self.map_image = Image.open(BytesIO(response.content))
                self.map_photo = ImageTk.PhotoImage(self.map_image)
                
                if hasattr(self, 'map_canvas'):
                    self.map_canvas.delete("all")
                    self.map_canvas.create_image(0, 0, anchor='nw', image=self.map_photo)
                    self.map_canvas.config(scrollregion=self.map_canvas.bbox("all"))
                    
                    # Add location markers on real map
                    self.add_location_markers_on_map()
        except Exception as e:
            print(f"Failed to load real map: {e}")
            # Fallback to drawn map
            self.draw_dehradun_map()
    
    def add_location_markers_on_map(self):
        """Add location markers on the real map"""
        # Coordinates are approximate for Dehradun locations on the map
        locations = [
            ("Clock Tower", 400, 400), ("Rajpur Road", 500, 350), 
            ("Clement Town", 650, 450), ("Mussoorie Road", 350, 320),
            ("Saharanpur Road", 750, 380), ("EC Road", 450, 480),
            ("Dharampur", 550, 520), ("Ballupur", 600, 400),
            ("Patel Nagar", 700, 420), ("GMS Road", 500, 380)
        ]
        
        for name, x, y in locations:
            marker = self.map_canvas.create_oval(x-8, y-8, x+8, y+8, 
                                                 fill='#3498db', outline='white', width=2)
            self.map_canvas.create_text(x, y-15, text=name, fill='white', 
                                        font=('Arial', 8, 'bold'))
            self.location_markers[name] = marker
            self.location_values[name] = 0
    
    def refresh_map(self):
        """Refresh the map"""
        self.load_real_map()
    
    def draw_radiation_overlay(self, location, value, level):
        """Draw semi-transparent radiation overlay on map"""
        if location not in self.location_markers:
            return
        
        # Get marker position
        marker = self.location_markers[location]
        coords = self.map_canvas.coords(marker)
        if not coords:
            return
            
        x = (coords[0] + coords[2]) // 2
        y = (coords[1] + coords[3]) // 2
        
        # Calculate radius based on radiation value
        radius = max(30, min(150, int(value / 2)))
        
        # Set color based on level
        if level == 'HIGH':
            color = '#ff0000'
            stipple = 'gray50'
        elif level == 'MODERATE':
            color = '#ffff00'
            stipple = 'gray25'
        else:
            color = '#00ff00'
            stipple = ''
        
        # Remove old overlay
        if f"overlay_{location}" in self.overlay_circles:
            self.map_canvas.delete(f"overlay_{location}")
        
        # Draw new overlay
        circle = self.map_canvas.create_oval(x - radius, y - radius, x + radius, y + radius,
                                            fill=color, outline='white', width=2,
                                            stipple=stipple, tags=f"overlay_{location}")
        self.overlay_circles.append(f"overlay_{location}")
        
        # Add value label
        self.map_canvas.delete(f"value_{location}")
        self.map_canvas.create_text(x, y - radius - 5, text=f"{value:.0f}", 
                                   fill='white', font=('Arial', 10, 'bold'),
                                   tags=f"value_{location}")
    
    def setup_compiler_view(self):
        """Setup enhanced compiler pipeline with visual block diagrams"""
        self.compiler_container = tk.Frame(self.content_frame, bg='#1a1f2e')
        
        # Title
        title_frame = tk.Frame(self.compiler_container, bg='#1a1f2e')
        title_frame.pack(fill='x', pady=10)
        tk.Label(title_frame, text="⚙️ Compiler Processing Pipeline", 
                font=('Arial', 20, 'bold'), bg='#1a1f2e', fg='#00d8ff').pack()
        
        # Create grid for compiler stages
        stages_grid = tk.Frame(self.compiler_container, bg='#1a1f2e')
        stages_grid.pack(fill='both', expand=True, pady=20, padx=20)
        
        # Configure grid weights
        for i in range(5):
            stages_grid.columnconfigure(i, weight=1)
        stages_grid.rowconfigure(0, weight=1)
        
        # Create visual stages
        self.compiler_stages = [
            CompilerStageVisualizer(stages_grid, "Lexical Analysis", "📝", "#3498db"),
            CompilerStageVisualizer(stages_grid, "Syntax Analysis", "🔍", "#e74c3c"),
            CompilerStageVisualizer(stages_grid, "Semantic Analysis", "🎯", "#f39c12"),
            CompilerStageVisualizer(stages_grid, "Optimization", "⚡", "#2ecc71"),
            CompilerStageVisualizer(stages_grid, "Code Generation", "💾", "#9b59b6")
        ]
        
        # Position stages in grid
        for i, stage in enumerate(self.compiler_stages):
            stage.frame.grid(row=0, column=i, padx=5, pady=5, sticky='nsew')
        
        # Navigation controls
        nav_frame = tk.Frame(self.compiler_container, bg='#1a1f2e')
        nav_frame.pack(pady=20)
        
        self.compiler_index = -1
        self.compiler_history = []
        
        tk.Button(nav_frame, text="◀ Previous Reading", command=self.show_previous_compiler,
                 bg='#3498db', fg='white', font=('Arial', 10, 'bold'), padx=15).pack(side='left', padx=5)
        tk.Button(nav_frame, text="Next Reading ▶", command=self.show_next_compiler,
                 bg='#3498db', fg='white', font=('Arial', 10, 'bold'), padx=15).pack(side='left', padx=5)
        
        # Current reading indicator
        self.reading_indicator = tk.Label(self.compiler_container, text="Reading: 0/0",
                                         bg='#1a1f2e', fg='white', font=('Arial', 10))
        self.reading_indicator.pack(pady=5)
    
    def setup_history_view(self):
        """Setup history and logs view"""
        self.history_container = tk.Frame(self.content_frame, bg='#1a1f2e')
        
        # Statistics frame
        stats_frame = tk.LabelFrame(self.history_container, text="Statistics Overview", 
                                   bg='#2c3e50', fg='white', font=('Arial', 12, 'bold'))
        stats_frame.pack(fill='x', padx=20, pady=10)
        
        stats_inner = tk.Frame(stats_frame, bg='#2c3e50')
        stats_inner.pack(pady=10)
        
        self.history_trend_label = tk.Label(stats_inner, text="Trend: --", 
                                           font=('Arial', 12), bg='#2c3e50', fg='white')
        self.history_trend_label.pack(side='left', padx=20)
        
        self.history_peak_label = tk.Label(stats_inner, text="Peak: --", 
                                          font=('Arial', 12), bg='#2c3e50', fg='white')
        self.history_peak_label.pack(side='left', padx=20)
        
        self.history_avg_label = tk.Label(stats_inner, text="Average: --", 
                                         font=('Arial', 12), bg='#2c3e50', fg='white')
        self.history_avg_label.pack(side='left', padx=20)
        
        # Logs display
        logs_frame = tk.LabelFrame(self.history_container, text="Detailed Logs", 
                                  bg='#2c3e50', fg='white', font=('Arial', 12, 'bold'))
        logs_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        self.logs_text = scrolledtext.ScrolledText(logs_frame, width=100, height=25,
                                                   bg='#34495e', fg='white',
                                                   font=('Courier', 10))
        self.logs_text.pack(fill='both', expand=True, padx=10, pady=10)
    
    def switch_view(self, view_name):
        """Switch between different views"""
        # Hide all views
        for view in ['dashboard', 'map', 'compiler', 'history']:
            if hasattr(self, f'{view}_container'):
                getattr(self, f'{view}_container').pack_forget()
        
        # Show selected view
        if hasattr(self, f'{view_name}_container'):
            getattr(self, f'{view_name}_container').pack(fill='both', expand=True)
            self.current_view = view_name
    
    def load_file(self):
        """Load data from CSV file"""
        from tkinter import filedialog
        filename = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("Text files", "*.txt")])
        
        if filename:
            self.data_source = []
            try:
                with open(filename, 'r') as file:
                    reader = csv.reader(file)
                    next(reader)
                    for row in reader:
                        if len(row) >= 2:
                            self.data_source.append(float(row[1]))
                messagebox.showinfo("Success", f"Loaded {len(self.data_source)} readings")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {e}")
    
    def start_data_stream(self):
        """Start streaming data in separate thread"""
        self.stream_thread = threading.Thread(target=self.stream_data, daemon=True)
        self.stream_thread.start()
    
    def stream_data(self):
        """Simulate real-time data streaming"""
        if not self.data_source:
            # Generate realistic data with patterns
            self.data_source = []
            for i in range(300):
                if i < 50:
                    val = random.randint(50, 80)
                elif i < 100:
                    val = random.randint(80, 150)
                elif i < 150:
                    val = random.randint(150, 250)
                else:
                    val = random.randint(60, 120)
                self.data_source.append(val)
        
        idx = 0
        while self.running:
            if idx >= len(self.data_source):
                idx = 0
                if messagebox.askyesno("Loop", "Data finished. Loop again?"):
                    continue
                else:
                    break
            
            value = self.data_source[idx]
            self.process_reading(value)
            idx += 1
            time.sleep(self.delay)
    
    def process_reading(self, raw_value):
        """Process reading through compiler pipeline"""
        timestamp = len(self.timestamps)
        stage_data = {}
        
        # 1. Lexical Analysis
        token = self.lexical.tokenize(timestamp, raw_value)
        stage_data['lexical'] = {'content': f"Value: {raw_value}"}
        
        # 2. Syntax Analysis
        validated_token, syntax_tree = self.syntax.validate(token)
        validated_value = validated_token['value'] if validated_token['valid'] else None
        
        syntax_content = f"Valid: {validated_token['valid']}"
        if syntax_tree['warnings']:
            syntax_content += f"\nWarnings: {', '.join(syntax_tree['warnings'])}"
        stage_data['syntax'] = {'content': syntax_content}
        
        if validated_value is None:
            return
        
        # 3. Semantic Analysis
        semantic_result = self.semantic.classify(validated_value)
        stage_data['semantic'] = {'content': f"Level: {semantic_result['level']}\nStatus: {semantic_result['status']}"}
        
        # 4. Optimization
        optimized_value = self.optimizer.smooth(validated_value)
        stage_data['optimization'] = {'content': f"Smoothed: {optimized_value:.1f}"}
        
        # 5. Code Generation
        final_output = self.generator.generate_output(raw_value, validated_value, 
                                                      semantic_result, optimized_value)
        stage_data['codegen'] = {'content': f"Final: {final_output['final_value']:.1f}\nLevel: {final_output['radiation_level']}"}
        
        # Store for compiler view
        self.compiler_history.append(stage_data)
        self.compiler_index = len(self.compiler_history) - 1
        self.update_compiler_view()
        
        # Update data storage
        self.timestamps.append(timestamp)
        self.raw_values.append(raw_value)
        self.validated_values.append(validated_value)
        self.optimized_values.append(optimized_value)
        self.history.append({
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'raw': raw_value,
            'validated': validated_value,
            'optimized': optimized_value,
            'level': semantic_result['level']
        })
        
        # Update UI
        self.root.after(0, self.update_dashboard, final_output, raw_value, optimized_value)
        self.root.after(0, self.update_map, optimized_value, semantic_result)
        self.root.after(0, self.update_graph)
        self.root.after(0, self.update_history_stats)
        self.update_source_estimation()
    
    def update_dashboard(self, output, raw_value, optimized_value):
        """Update dashboard display"""
        self.value_label.config(text=f"Current Radiation: {output['final_value']:.1f}")
        
        level = output['radiation_level']
        color = {'LOW': '#00ff00', 'MODERATE': '#ffff00', 'HIGH': '#ff0000'}[level]
        self.level_label.config(text=f"Level: {level}", fg=color)
        self.status_label.config(text=f"Status: {output['safety_status']}", fg=color)
        
        # Update signal bar
        signal_level = min(100, int(optimized_value / 2.5))
        self.signal_canvas.delete("bar")
        self.signal_canvas.create_rectangle(10, 10, 10 + signal_level * 2.8, 30, 
                                           fill=color, tags="bar", width=0)
        
        # Check alerts with audio
        current_time = time.time()
        if optimized_value > 200:
            self.alert_label.config(text="⚠️ HIGH RADIATION DETECTED! Evacuate area immediately! ⚠️",
                                   font=('Arial', 12, 'bold'))
            if not self.audio_muted and (current_time - self.last_alert_time) > 2:
                self.play_alert_sound(high=True)
                self.last_alert_time = current_time
        elif optimized_value > 150:
            self.alert_label.config(text="⚠️ Moderate Radiation - Maintain safe distance",
                                   font=('Arial', 11))
            if not self.audio_muted and (current_time - self.last_alert_time) > 3:
                self.play_alert_sound(high=False)
                self.last_alert_time = current_time
        else:
            self.alert_label.config(text="✓ Safe radiation levels - Normal operations")
        
        # Update status indicator
        self.status_indicator.delete('indicator')
        status_color = '#00ff00' if self.running else '#ff0000'
        self.status_indicator.create_oval(5, 5, 15, 15, fill=status_color, tags='indicator')
    
    def update_map(self, value, semantic_result):
        """Update map with radiation data"""
        # Select random location for demonstration
        location = random.choice(list(self.location_markers.keys()))
        
        # Update marker color
        colors = {'LOW': '#00ff00', 'MODERATE': '#ffff00', 'HIGH': '#ff0000'}
        color = colors[semantic_result['level']]
        
        # Get marker coordinates
        coords = self.map_canvas.coords(self.location_markers[location])
        if coords:
            x = (coords[0] + coords[2]) // 2
            y = (coords[1] + coords[3]) // 2
            
            # Update marker
            self.map_canvas.delete(self.location_markers[location])
            size = 8 + int(value / 20)
            marker = self.map_canvas.create_oval(x - size, y - size, x + size, y + size,
                                                fill=color, outline='white', width=2)
            self.location_markers[location] = marker
            self.location_values[location] = value
            
            # Draw radiation overlay
            self.draw_radiation_overlay(location, value, semantic_result['level'])
    
    def update_graph(self):
        """Update real-time graph"""
        self.ax.clear()
        self.ax.plot(list(self.timestamps), list(self.optimized_values), 
                    '#00d8ff', linewidth=2, label='Optimized')
        self.ax.plot(list(self.timestamps), list(self.raw_values), 
                    '#ff6b6b', alpha=0.5, linewidth=1, label='Raw')
        self.ax.fill_between(list(self.timestamps), list(self.optimized_values), 
                             alpha=0.3, color='#00d8ff')
        self.ax.set_xlabel('Time (samples)', color='white')
        self.ax.set_ylabel('Radiation Value', color='white')
        self.ax.set_title('Real-time Radiation Monitoring', color='white', fontsize=14)
        self.ax.legend(loc='upper left', facecolor='#2c3e50', edgecolor='white')
        self.ax.grid(True, alpha=0.3)
        self.ax.set_facecolor('#34495e')
        self.ax.tick_params(colors='white')
        
        if self.optimized_values:
            self.ax.set_ylim(0, max(max(self.optimized_values) * 1.2, 300))
        
        self.canvas.draw()
    
    def update_compiler_view(self):
        """Update compiler view with visual block diagrams"""
        if self.compiler_index >= 0 and self.compiler_index < len(self.compiler_history):
            data = self.compiler_history[self.compiler_index]
            
            stages = ['lexical', 'syntax', 'semantic', 'optimization', 'codegen']
            for i, stage in enumerate(stages):
                if stage in data and i < len(self.compiler_stages):
                    stage_info = data[stage]
                    display_text = stage_info['content'].split('\n')[0][:30]
                    self.compiler_stages[i].update_display(display_text)
            
            self.reading_indicator.config(text=f"Reading: {self.compiler_index + 1}/{len(self.compiler_history)}")
    
    def show_previous_compiler(self):
        """Show previous compiler stage data"""
        if self.compiler_index > 0:
            self.compiler_index -= 1
            self.update_compiler_view()
    
    def show_next_compiler(self):
        """Show next compiler stage data"""
        if self.compiler_index < len(self.compiler_history) - 1:
            self.compiler_index += 1
            self.update_compiler_view()
    
    def update_history_stats(self):
        """Update statistics in history view"""
        if self.optimized_values:
            values = list(self.optimized_values)
            avg = np.mean(values[-20:]) if len(values) > 20 else np.mean(values)
            peak = max(values)
            
            # Update dashboard stats
            self.avg_label.config(text=f"{avg:.1f}")
            self.peak_label.config(text=f"{peak:.1f}")
            
            # Determine trend
            if len(values) > 10:
                recent_avg = np.mean(values[-5:])
                older_avg = np.mean(values[-10:-5]) if len(values) >= 10 else recent_avg
                
                if recent_avg > older_avg:
                    trend = f"↑ +{((recent_avg - older_avg) / older_avg * 100):.1f}%"
                elif recent_avg < older_avg:
                    trend = f"↓ -{((older_avg - recent_avg) / older_avg * 100):.1f}%"
                else:
                    trend = "→ Stable"
                
                self.trend_label.config(text=trend)
                self.history_trend_label.config(text=f"Trend: {trend}")
            
            self.history_peak_label.config(text=f"Peak: {peak:.1f}")
            self.history_avg_label.config(text=f"Average: {avg:.1f}")
            
            # Update logs
            if self.history:
                latest = self.history[-1]
                log_entry = f"[{latest['timestamp']}] Raw: {latest['raw']:.1f} → Optimized: {latest['optimized']:.1f} [{latest['level']}]\n"
                self.logs_text.insert(tk.END, log_entry)
                self.logs_text.see(tk.END)
                
                if len(self.logs_text.get(1.0, tk.END).split('\n')) > 100:
                    self.logs_text.delete(1.0, 2.0)
    
    def update_source_estimation(self):
        """Update source estimation"""
        source, confidence = self.source_estimator.estimate(list(self.optimized_values))
        self.source_label.config(text=f"Source: {source}")
        confidence_color = {'High': '#00ff00', 'Medium': '#ffff00', 'Low': '#ff0000'}
        color = confidence_color.get(confidence, '#ffffff')
        self.confidence_label.config(text=f"Confidence: {confidence}", fg=color)
    
    def play_alert_sound(self, high=True):
        """Play alert sound for radiation warnings"""
        try:
            if SOUND_AVAILABLE:
                if high:
                    # High radiation - urgent beep pattern
                    for _ in range(3):
                        if hasattr(winsound, 'Beep'):
                            winsound.Beep(1000, 200)
                        time.sleep(0.1)
                else:
                    if hasattr(winsound, 'Beep'):
                        winsound.Beep(800, 300)
        except Exception as e:
            print(f"Sound error: {e}")
    
    def toggle_mute(self):
        """Toggle audio alerts"""
        self.audio_muted = not self.audio_muted
        if self.audio_muted:
            self.mute_btn.config(text="🔇 Unmute", bg='#e74c3c')
        else:
            self.mute_btn.config(text="🔊 Mute", bg='#0f3460')
    
    def stop_stream(self):
        """Stop data streaming"""
        self.running = False
        self.status_indicator.delete('indicator')
        self.status_indicator.create_oval(5, 5, 15, 15, fill='#ff0000', tags='indicator')
    
    def restart_stream(self):
        """Restart data streaming"""
        if not self.running:
            self.running = True
            self.start_data_stream()
            self.status_indicator.delete('indicator')
            self.status_indicator.create_oval(5, 5, 15, 15, fill='#00ff00', tags='indicator')

def generate_sample_data():
    """Generate sample CSV data for testing"""
    import csv
    import random
    
    with open('radiation_data_dehradun.csv', 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['timestamp', 'value', 'location'])
        
        locations = ["Clock Tower", "Rajpur Road", "Clement Town", "Mussoorie Road"]
        for i in range(200):
            hour = i % 24
            if 8 <= hour <= 20:
                value = random.randint(100, 250)
            else:
                value = random.randint(50, 120)
            location = random.choice(locations)
            writer.writerow([i, value, location])
    
    print("Sample data generated: radiation_data_dehradun.csv")

if __name__ == "__main__":
    # Generate sample data if needed
    import os
    if not os.path.exists('radiation_data_dehradun.csv'):
        generate_sample_data()
    
    # Create and run application
    root = tk.Tk()
    app = RadiationMonitoringSystem(root)
    root.mainloop()
