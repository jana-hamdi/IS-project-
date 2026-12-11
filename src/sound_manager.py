
import os
import pygame


class SoundManager:
    def __init__(self):
        # Project paths
        self.project_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )

        self.sounds_dir = os.path.join(
            self.project_dir,
            "Assets",
            "sounds",
            "sounds"
        )

        # Initialize audio mixer if needed
        if not pygame.mixer.get_init():
            pygame.mixer.init()

        # Volume settings
        self.effects_volume = 0.7
        self.music_volume = 0.5

        # Sound effects
        self.effects = {
            "bomb_place": "bomb_place.wav",
            "explosion": "explosion.wav",
            "box_break": "box_break.wav",
            "hurt": "hurt.wav",
            "win": "win.wav",
            "lose": "lose.wav",
            "click": "click.wav",
        }

        # Music tracks
        self.music_tracks = {
            "menu": "menu_music.ogg",
            "game": "game_music.ogg",
        }

        self.loaded_effects = {}
        self.current_music = None

        self._load_effects()

    def _load_effects(self):
        """Load all sound effects into memory."""
        for name, filename in self.effects.items():
            path = os.path.join(self.sounds_dir, filename)

            if not os.path.isfile(path):
                raise FileNotFoundError(
                    f"Sound file not found: {path}"
                )

            sound = pygame.mixer.Sound(path)
            sound.set_volume(self.effects_volume)

            self.loaded_effects[name] = sound

    def play(self, sound_name):
        """Play a sound effect by its name."""
        sound = self.loaded_effects.get(sound_name)

        if sound is None:
            print(f"Warning: Unknown sound effect '{sound_name}'")
            return

        sound.play()

    def play_music(self, track_name, loops=-1):
        """Play background music. loops=-1 means infinite looping."""
        filename = self.music_tracks.get(track_name)

        if filename is None:
            print(f"Warning: Unknown music track '{track_name}'")
            return

        if self.current_music == track_name and pygame.mixer.music.get_busy():
            return

        path = os.path.join(self.sounds_dir, filename)

        if not os.path.isfile(path):
            raise FileNotFoundError(
                f"Music file not found: {path}"
            )

        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(self.music_volume)
        pygame.mixer.music.play(loops)

        self.current_music = track_name

    def stop_music(self):
        """Stop the currently playing music."""
        pygame.mixer.music.stop()
        self.current_music = None

    def set_effects_volume(self, volume):
        """Set sound effects volume (0.0 to 1.0)."""
        self.effects_volume = max(0.0, min(1.0, volume))

        for sound in self.loaded_effects.values():
            sound.set_volume(self.effects_volume)

    def set_music_volume(self, volume):
        """Set background music volume (0.0 to 1.0)."""
        self.music_volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.music_volume)

    def pause_music(self):
        pygame.mixer.music.pause()

    def resume_music(self):
        pygame.mixer.music.unpause()
