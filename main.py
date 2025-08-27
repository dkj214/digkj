import sys
import os
import random
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QFrame, QFileDialog, QSlider, QLabel, QListWidget,
    QLineEdit, QSplitter, QListWidgetItem, QDialog, QFormLayout,
    QDialogButtonBox, QDoubleSpinBox, QTabWidget, QTreeView, QTreeWidgetItem,
    QHeaderView, QTextEdit
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPalette, QColor

import vlc
import database
import ai_assistant

class AddSingerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Singer")
        self.form_layout = QFormLayout(self)
        self.name_input = QLineEdit(self)
        self.key_change_input = QDoubleSpinBox(self)
        self.key_change_input.setRange(-6, 6)
        self.key_change_input.setSingleStep(0.5)
        self.key_change_input.setValue(0)
        self.form_layout.addRow("Singer's Name:", self.name_input)
        self.form_layout.addRow("Key Change (Semitones):", self.key_change_input)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, self)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        self.form_layout.addWidget(button_box)

    def get_data(self):
        return self.name_input.text(), self.key_change_input.value()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Karaoke Player")
        database.create_tables()

        # --- Media Players ---
        self.vlc_instance = vlc.Instance()
        self.media_player = self.vlc_instance.media_player_new() # For karaoke tracks
        self.filler_player = self.vlc_instance.media_player_new() # For filler music
        self.filler_playlist = []

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(splitter)

        # --- Left Pane (Tabs) ---
        left_pane = QWidget()
        left_layout = QVBoxLayout(left_pane)
        self.tab_widget = QTabWidget()
        left_layout.addWidget(self.tab_widget)

        # --- Library Tab ---
        self.library_tab = QWidget()
        library_layout = QVBoxLayout(self.library_tab)
        library_layout.addWidget(QLabel("<h2>Song Library</h2>"))
        self.import_folder_button = QPushButton("Import Music Folder")
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search for a song...")
        self.song_list_widget = QListWidget()
        self.add_to_queue_button = QPushButton("Add Selected Song to Queue")
        self.add_to_queue_button.setEnabled(False)
        library_layout.addWidget(self.import_folder_button)
        library_layout.addWidget(self.search_bar)
        library_layout.addWidget(self.song_list_widget)
        library_layout.addWidget(self.add_to_queue_button)
        self.tab_widget.addTab(self.library_tab, "Library")

        # --- History Tab ---
        self.history_tab = QWidget()
        history_layout = QVBoxLayout(self.history_tab)
        history_layout.addWidget(QLabel("<h2>Singer History</h2>"))
        from PySide6.QtGui import QStandardItemModel
        self.history_tree_widget = QTreeView()
        self.history_tree_widget.setModel(QStandardItemModel())
        self.history_tree_widget.setHeaderHidden(True)
        history_layout.addWidget(self.history_tree_widget)
        history_buttons_layout = QHBoxLayout()
        self.refresh_history_button = QPushButton("Refresh History")
        self.history_to_queue_button = QPushButton("Send to Queue")
        self.history_to_queue_button.setEnabled(False)
        history_buttons_layout.addWidget(self.refresh_history_button)
        history_buttons_layout.addWidget(self.history_to_queue_button)
        history_layout.addLayout(history_buttons_layout)
        self.tab_widget.addTab(self.history_tab, "History")

        # --- Filler Music Tab ---
        self.filler_music_tab = QWidget()
        filler_layout = QVBoxLayout(self.filler_music_tab)
        filler_layout.addWidget(QLabel("<h2>Filler Music Playlist</h2>"))
        self.filler_music_widget = QListWidget()
        filler_layout.addWidget(self.filler_music_widget)
        filler_buttons_layout = QHBoxLayout()
        self.add_filler_button = QPushButton("Add Files")
        self.clear_filler_button = QPushButton("Clear Playlist")
        filler_buttons_layout.addWidget(self.add_filler_button)
        filler_buttons_layout.addWidget(self.clear_filler_button)
        filler_layout.addLayout(filler_buttons_layout)
        self.enable_filler_music_button = QPushButton("Enable Filler Music")
        self.enable_filler_music_button.setCheckable(True)
        filler_layout.addWidget(self.enable_filler_music_button)
        self.tab_widget.addTab(self.filler_music_tab, "Filler Music")

        # --- AI Assistant Tab ---
        self.ai_tab = QWidget()
        ai_layout = QVBoxLayout(self.ai_tab)
        ai_layout.addWidget(QLabel("<h2>AI Assistant</h2>"))
        self.ai_output_text = QTextEdit()
        self.ai_output_text.setReadOnly(True)
        ai_layout.addWidget(self.ai_output_text)
        ai_buttons_layout = QHBoxLayout()
        self.song_trivia_button = QPushButton("Song Trivia")
        self.daily_trivia_button = QPushButton("Daily Trivia")
        self.kj_banter_button = QPushButton("KJ Banter")
        ai_buttons_layout.addWidget(self.song_trivia_button)
        ai_buttons_layout.addWidget(self.daily_trivia_button)
        ai_buttons_layout.addWidget(self.kj_banter_button)
        ai_layout.addLayout(ai_buttons_layout)
        self.tab_widget.addTab(self.ai_tab, "AI Assistant")

        # --- Rotation Queue (Below Tabs) ---
        left_layout.addWidget(QLabel("<h2>Rotation Queue</h2>"))
        self.rotation_queue_widget = QListWidget()
        left_layout.addWidget(self.rotation_queue_widget)

        # --- Right Pane (Player) ---
        right_pane = QWidget()
        right_layout = QVBoxLayout(right_pane)
        self.now_singing_label = QLabel("<h3>Nothing Playing</h3>")
        self.now_singing_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.now_singing_label)
        self.video_frame = QFrame()
        self.video_frame.setFrameShape(QFrame.Shape.Box)
        palette = self.video_frame.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(0, 0, 0))
        self.video_frame.setPalette(palette)
        self.video_frame.setAutoFillBackground(True)
        right_layout.addWidget(self.video_frame)
        controls_layout = QHBoxLayout()
        self.next_singer_button = QPushButton("Start Show / Next Singer")
        self.play_button = QPushButton("Play")
        self.pause_button = QPushButton("Pause")
        self.stop_button = QPushButton("Stop")
        controls_layout.addWidget(self.next_singer_button)
        controls_layout.addWidget(self.play_button)
        controls_layout.addWidget(self.pause_button)
        controls_layout.addWidget(self.stop_button)
        right_layout.addLayout(controls_layout)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 1000)
        right_layout.addWidget(self.slider)

        self.next_singers_label = QLabel("Up Next: ")
        self.next_singers_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.next_singers_label)

        splitter.addWidget(left_pane)
        splitter.addWidget(right_pane)
        splitter.setSizes([400, 600])

        self.setup_connections()

        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.update_slider)

        if sys.platform.startswith('linux'):
            self.media_player.set_xwindow(self.video_frame.winId())
        elif sys.platform.startswith('win32'):
            self.media_player.set_hwnd(self.video_frame.winId())
        elif sys.platform.startswith('darwin'):
            self.media_player.set_nsobject(self.video_frame.winId())

        self.search_songs()
        self.populate_history_tab()
        self.load_filler_playlist()
        self.update_next_singers_display()

    def setup_connections(self):
        # Main Player Events
        main_events = self.media_player.event_manager()
        main_events.event_attach(vlc.EventType.MediaPlayerStopped, self.handle_main_player_stop)
        main_events.event_attach(vlc.EventType.MediaPlayerEndReached, self.handle_main_player_stop)
        main_events.event_attach(vlc.EventType.MediaPlayerPlaying, self.handle_main_player_start)

        # Filler Player Events
        filler_events = self.filler_player.event_manager()
        filler_events.event_attach(vlc.EventType.MediaPlayerEndReached, self.play_next_filler_track)

        # Player controls
        self.play_button.clicked.connect(self.play_video)
        self.pause_button.clicked.connect(self.pause_video)
        self.stop_button.clicked.connect(self.stop_video)
        self.slider.sliderMoved.connect(self.set_position)
        self.next_singer_button.clicked.connect(self.start_next_singer)

        # Library Tab
        self.import_folder_button.clicked.connect(self.import_folder)
        self.search_bar.textChanged.connect(self.search_songs)
        self.song_list_widget.currentItemChanged.connect(self.update_add_to_queue_button_state)
        self.add_to_queue_button.clicked.connect(self.add_to_queue)

        # History Tab
        self.refresh_history_button.clicked.connect(self.populate_history_tab)
        self.history_tree_widget.selectionModel().selectionChanged.connect(self.update_history_buttons_state)
        self.history_to_queue_button.clicked.connect(self.add_history_to_queue)

        # Filler Music Tab
        self.add_filler_button.clicked.connect(self.add_filler_files)
        self.clear_filler_button.clicked.connect(self.clear_filler_playlist)

        # AI Assistant Tab
        self.song_trivia_button.clicked.connect(self.get_song_trivia)
        self.daily_trivia_button.clicked.connect(self.get_daily_trivia)
        self.kj_banter_button.clicked.connect(self.get_kj_banter)

    # --- AI Assistant Logic ---
    def get_song_trivia(self):
        current_text = self.now_singing_label.text()
        if "Nothing Playing" in current_text:
            self.ai_output_text.setText("Start playing a song to get trivia for it!")
            return

        # Text is like "<h3>Now Singing: Singer - Song</h3>"
        parts = current_text.replace("<h3>Now Singing: ", "").replace("</h3>", "")
        try:
            singer, song = parts.split(' - ', 1)
            # This is a simple parser, might not work for all filenames
            # A real app would need a more robust way to get artist/title
            # For now, we assume the singer is the artist for trivia purposes.
            trivia = ai_assistant.get_song_trivia(singer, song)
            self.ai_output_text.setText(trivia)
        except ValueError:
            self.ai_output_text.setText("Could not determine the current song and artist from the display.")

    def get_daily_trivia(self):
        trivia = ai_assistant.get_daily_trivia()
        self.ai_output_text.setText(trivia)

    def get_kj_banter(self):
        if self.rotation_queue_widget.count() == 0:
            self.ai_output_text.setText("Add a singer to the queue to get some banter!")
            return

        next_item = self.rotation_queue_widget.item(0)
        item_data = next_item.data(Qt.ItemDataRole.UserRole)
        singer = item_data['singer_name']

        # We need to guess artist/title from the filename
        filename = item_data['filename']
        try:
            artist, title = filename.split(' - ', 1)
            # Clean up title by removing extension
            title = os.path.splitext(title)[0]
        except ValueError:
            artist = "the original artist"
            title = filename

        banter = ai_assistant.get_kj_banter(singer, artist, title)
        self.ai_output_text.setText(banter)


    # --- Filler Music Logic ---
    def load_filler_playlist(self):
        self.filler_playlist = database.get_filler_music()
        self.filler_music_widget.clear()
        for fp in self.filler_playlist:
            self.filler_music_widget.addItem(os.path.basename(fp))
        print(f"Loaded {len(self.filler_playlist)} filler tracks.")

    def add_filler_files(self):
        filepaths, _ = QFileDialog.getOpenFileNames(self, "Select Filler Music Files")
        if filepaths:
            database.add_filler_music(filepaths)
            self.load_filler_playlist()

    def clear_filler_playlist(self):
        database.clear_filler_music()
        self.load_filler_playlist()

    def handle_main_player_stop(self, event):
        print("Main player stopped, starting filler music.")
        self.play_next_filler_track()

    def handle_main_player_start(self, event):
        print("Main player started, stopping filler music.")
        if self.filler_player.is_playing():
            self.filler_player.stop()

    def play_next_filler_track(self, event=None):
        if self.enable_filler_music_button.isChecked() and self.filler_playlist and not self.media_player.is_playing():
            filepath = random.choice(self.filler_playlist)
            media = self.vlc_instance.media_new(filepath)
            self.filler_player.set_media(media)
            self.filler_player.play()
            print(f"Playing filler track: {filepath}")

    # --- Main App Logic ---
    def start_next_singer(self):
        if self.rotation_queue_widget.count() == 0:
            return
        queue_item = self.rotation_queue_widget.takeItem(0)
        item_data = queue_item.data(Qt.ItemDataRole.UserRole)
        database.add_song_to_history(item_data['singer_id'], item_data['filepath'], item_data['key_change'])
        self.now_singing_label.setText(f"<h3>Now Singing: {item_data['singer_name']} - {item_data['filename']}</h3>")
        self.play_file(item_data['filepath'], item_data['key_change'])
        self.rotation_queue_widget.addItem(queue_item)
        self.populate_history_tab()
        self.update_next_singers_display()

    def update_next_singers_display(self):
        """Updates the label that shows the next few singers."""
        next_up = []
        # Get the next 3 singers, or fewer if the queue is short
        for i in range(min(3, self.rotation_queue_widget.count())):
            item = self.rotation_queue_widget.item(i)
            # The item text is like "Singer - Song (Key: +1.0)". We just want the singer.
            singer_name = item.text().split(' - ')[0]
            if singer_name not in next_up: # Avoid showing the same singer multiple times if they're up again soon
                 next_up.append(singer_name)

        if next_up:
            display_text = "Up Next: " + ", ".join(next_up)
        else:
            display_text = "Up Next: "
        self.next_singers_label.setText(display_text)

    def update_add_to_queue_button_state(self):
        self.add_to_queue_button.setEnabled(self.song_list_widget.currentItem() is not None)

    def add_to_queue(self, singer_name=None, key_change=0, song_item=None):
        if song_item is None:
            song_item = self.song_list_widget.currentItem()
        if not song_item:
            return
        if singer_name is None:
            dialog = AddSingerDialog(self)
            if not dialog.exec():
                return
            singer_name, key_change = dialog.get_data()
        if not singer_name:
            return
        song_filepath = song_item.data(Qt.ItemDataRole.UserRole)
        song_filename = song_item.text()
        singer_id = database.add_or_get_singer(singer_name)
        display_text = f"{singer_name} - {song_filename} (Key: {key_change:+.1f})"
        queue_item = QListWidgetItem(display_text)
        item_data = {
            "singer_id": singer_id, "singer_name": singer_name,
            "filepath": song_filepath, "filename": song_filename,
            "key_change": key_change
        }
        queue_item.setData(Qt.ItemDataRole.UserRole, item_data)
        self.rotation_queue_widget.addItem(queue_item)
        self.update_next_singers_display()

    def add_history_to_queue(self):
        selected_indexes = self.history_tree_widget.selectedIndexes()
        if not selected_indexes:
            return
        selected_item = selected_indexes[0].model().itemFromIndex(selected_indexes[0])
        if not selected_item.parent():
            return
        item_data = selected_item.data(Qt.ItemDataRole.UserRole)
        song_item = QListWidgetItem(item_data['filename'])
        song_item.setData(Qt.ItemDataRole.UserRole, item_data['filepath'])
        self.add_to_queue(
            singer_name=item_data['singer_name'],
            key_change=item_data['key_change'],
            song_item=song_item
        )

    def populate_history_tab(self):
        from PySide6.QtGui import QStandardItemModel, QStandardItem
        history_data = database.get_singer_history()
        model = QStandardItemModel()
        self.history_tree_widget.setModel(model)
        singers = {}
        for record in history_data:
            singer_name = record['singer_name']
            if singer_name not in singers:
                singers[singer_name] = QStandardItem(singer_name)
                model.appendRow(singers[singer_name])
            song_text = f"{record['filename']} (Key: {record['key_change']:+.1f}) at {record['played_at']}"
            song_item = QStandardItem(song_text)
            song_item.setData({
                "singer_name": singer_name, "filepath": record['filepath'],
                "filename": record['filename'], "key_change": record['key_change']
            }, Qt.ItemDataRole.UserRole)
            singers[singer_name].appendRow(song_item)
        self.update_history_buttons_state()

    def update_history_buttons_state(self):
        selected_indexes = self.history_tree_widget.selectedIndexes()
        is_song_selected = False
        if selected_indexes:
            selected_item = selected_indexes[0].model().itemFromIndex(selected_indexes[0])
            if selected_item and selected_item.parent():
                is_song_selected = True
        self.history_to_queue_button.setEnabled(is_song_selected)

    def import_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Select Music Folder")
        if folder_path:
            database.scan_and_add_folder(folder_path)
            self.search_songs()

    def search_songs(self):
        query = self.search_bar.text()
        results = database.search_songs(query)
        self.song_list_widget.clear()
        for song in results:
            item = QListWidgetItem(song['filename'])
            item.setData(Qt.ItemDataRole.UserRole, song['filepath'])
            self.song_list_widget.addItem(item)

    def play_file(self, filepath, key_change=0):
        media = self.vlc_instance.media_new(filepath)
        if key_change != 0:
            pitch_multiplier = 2**(float(key_change) / 12.0)
            media.add_option(f'audio-filter=scaletempo')
            media.add_option(f'scaletempo-pitch={pitch_multiplier}')
        self.media_player.set_media(media)
        self.play_video()

    def play_video(self):
        if self.media_player.get_media() is not None:
            self.media_player.play()
            self.timer.start()

    def pause_video(self):
        self.media_player.pause()
        self.timer.stop()

    def stop_video(self):
        self.media_player.stop()
        self.timer.stop()
        self.slider.setValue(0)
        self.now_singing_label.setText("<h3>Nothing Playing</h3>")

    def set_position(self, position):
        self.media_player.set_position(position / 1000.0)

    def update_slider(self):
        position = self.media_player.get_position()
        self.slider.setValue(int(position * 1000))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.resize(1000, 600)
    main_window.show()
    sys.exit(app.exec())
