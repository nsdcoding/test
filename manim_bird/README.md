# Manim blackbird

A realistic blackbird in flight, drawn entirely from vector shapes in Manim and animated.

- `bird.py`: the scene script
- `blackbird_flight.mp4`: rendered animation (1080p60, about 21 s)
- `blackbird_portrait.png`: still frame in the reference pose

```bash
pip install manim
manim -pqh bird.py BlackbirdFlight      # full animation
manim -s -qh bird.py BlackbirdPortrait  # still frame
```
