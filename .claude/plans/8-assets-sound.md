# 8-assets-sound: Implement asset loader and sound system

## Goal
Create the singleton asset loader for sounds and fonts, with proper channel management and graceful fallbacks.

## Context
Design doc §9 (Sound Design — Mixer Setup, Sound Channels, munch alternation, siren transitions). See `/docs/research/pacman-pygame-design.md`.

## Approach
1. Create `core/assets.py` with `Assets` singleton class:
   - Class-level instance (module-level singleton pattern)
   - `init(headless=False)`: initialize mixer and load assets
   - If headless: skip all loading, provide silent stubs
2. Mixer setup (in init):
   - `pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)`
   - `pygame.mixer.set_num_channels(8)`
   - Channel constants: CH_INTRO=0, CH_MUNCH=1, CH_SIREN=2, CH_GHOST_EATEN=3, CH_DEATH=4, CH_EXTRA_LIFE=5
3. Sound loading:
   - Load from `assets/sounds/` directory
   - Files: intro.wav, munch_a.wav, munch_b.wav, siren.wav, power_siren.wav, ghost_eaten.wav, death.wav, extra_life.wav
   - `convert()` each sound after loading
   - If file missing: log warning, create silent placeholder (don't crash)
4. Sound playback methods:
   - `play_munch()`: alternates between munch_a and munch_b (boolean toggle)
   - `play_siren()`: loop siren on CH_SIREN
   - `play_power_siren()`: stop CH_SIREN, play power_siren looped on CH_SIREN
   - `stop_power_siren()`: stop CH_SIREN, resume normal siren
   - `play_ghost_eaten()`: one-shot on CH_GHOST_EATEN
   - `play_death()`: one-shot on CH_DEATH
   - `play_extra_life()`: one-shot on CH_EXTRA_LIFE
   - `play_intro()`: one-shot on CH_INTRO
   - `stop_all()`: stop all channels
5. Font loading:
   - Load PressStart2P.ttf from assets/fonts/ at multiple sizes
   - Fallback to pygame default font if not found
   - Cache loaded fonts by size
6. Asset access:
   - `get_font(size)` → pygame.Font
   - All sounds accessible via playback methods (not raw Sound objects)

## Files
- `core/assets.py` — Assets singleton (~150-220 lines)

## Acceptance Criteria
- [ ] Mixer initializes with correct settings (44100Hz, 8 channels)
- [ ] Sounds play on correct dedicated channels
- [ ] Munch alternation toggles between a/b per call
- [ ] Siren/power_siren transitions are hard cuts (no crossfade)
- [ ] Missing sound files don't crash — silent fallback
- [ ] Font loading with fallback to default
- [ ] Headless mode skips all loading

## Learnings
None yet.

## Notes
- Sound files may not exist yet in the project — the loader must handle this gracefully
- The siren transitions are hard cuts: stop one, start the other immediately
- Munch alternation is a simple boolean toggle, no complex logic
- The singleton pattern: `assets = Assets()` at module level, import and use globally
- Don't create Sound objects during gameplay — all loaded at init
