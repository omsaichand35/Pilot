"""Animation utilities for smooth UI transitions."""
import time
import threading
from typing import Callable, Optional, Any
from dataclasses import dataclass
from enum import Enum


class EasingFunction:
    """Collection of easing functions for animations."""
    
    @staticmethod
    def linear(t: float) -> float:
        return t
    
    @staticmethod
    def ease_out_cubic(t: float) -> float:
        return 1 - pow(1 - t, 3)
    
    @staticmethod
    def ease_in_cubic(t: float) -> float:
        return t * t * t
    
    @staticmethod
    def ease_in_out_cubic(t: float) -> float:
        return 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2
    
    @staticmethod
    def ease_out_quart(t: float) -> float:
        return 1 - pow(1 - t, 4)
    
    @staticmethod
    def ease_in_out_quart(t: float) -> float:
        return 8 * t * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 4) / 2
    
    @staticmethod
    def ease_out_expo(t: float) -> float:
        return 1 - pow(2, -10 * t) if t != 1 else 1
    
    @staticmethod
    def ease_in_out_expo(t: float) -> float:
        if t == 0:
            return 0
        if t == 1:
            return 1
        if t < 0.5:
            return pow(2, 20 * t - 10) / 2
        return (2 - pow(2, -20 * t + 10)) / 2


ease_out_cubic = EasingFunction.ease_out_cubic
ease_in_cubic = EasingFunction.ease_in_cubic
ease_in_out_cubic = EasingFunction.ease_in_out_cubic


@dataclass
class AnimationConfig:
    """Configuration for an animation."""
    duration_ms: int = 300
    easing: Callable[[float], float] = ease_out_cubic
    on_update: Optional[Callable[[float], None]] = None
    on_complete: Optional[Callable[[], None]] = None


class Animation:
    """Smooth property animation with easing."""
    
    def __init__(self, config: AnimationConfig):
        self.config = config
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def start(self, start_value: float, end_value: float) -> None:
        """Start animation from start_value to end_value."""
        if self._running:
            self.stop()
        
        self._stop_event.clear()
        self._running = True
        
        def run():
            start_time = time.perf_counter()
            duration_sec = self.config.duration_ms / 1000.0
            
            while self._running and not self._stop_event.is_set():
                elapsed = time.perf_counter() - start_time
                progress = min(elapsed / duration_sec, 1.0)
                
                eased = self.config.easing(progress)
                current = start_value + (end_value - start_value) * eased
                
                if self.config.on_update:
                    try:
                        self.config.on_update(current)
                    except Exception:
                        pass
                
                if progress >= 1.0:
                    break
                
                time.sleep(1/60)  # ~60 FPS
            
            self._running = False
            if self.config.on_complete and not self._stop_event.is_set():
                try:
                    self.config.on_complete()
                except Exception:
                    pass
        
        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
    
    def stop(self) -> None:
        """Stop animation immediately."""
        self._stop_event.set()
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.1)
    
    @property
    def is_running(self) -> bool:
        return self._running


def animate_property(
    widget: Any,
    property_name: str,
    start_value: float,
    end_value: float,
    duration_ms: int = 300,
    easing: Callable[[float], float] = ease_out_cubic,
    on_complete: Optional[Callable[[], None]] = None,
) -> Animation:
    """Convenience function to animate a widget property."""
    def update(value: float):
        setattr(widget, property_name, value)
    
    config = AnimationConfig(
        duration_ms=duration_ms,
        easing=easing,
        on_update=update,
        on_complete=on_complete,
    )
    anim = Animation(config)
    anim.start(start_value, end_value)
    return anim


class SlideAnimation:
    """Slide animation for panels and widgets."""
    
    @staticmethod
    def slide_in(widget: Any, direction: str = "left", 
                 duration_ms: int = 300, on_complete: Optional[Callable] = None) -> Animation:
        """Slide widget into view."""
        # Implementation depends on widget framework (CustomTkinter/Tkinter)
        # This is a placeholder for the actual sliding logic
        pass
    
    @staticmethod
    def slide_out(widget: Any, direction: str = "left",
                  duration_ms: int = 300, on_complete: Optional[Callable] = None) -> Animation:
        """Slide widget out of view."""
        pass


class FadeAnimation:
    """Fade in/out animation."""
    
    @staticmethod
    def fade_in(widget: Any, duration_ms: int = 200, 
                on_complete: Optional[Callable] = None) -> Animation:
        """Fade widget in."""
        pass
    
    @staticmethod
    def fade_out(widget: Any, duration_ms: int = 200,
                 on_complete: Optional[Callable] = None) -> Animation:
        """Fade widget out."""
        pass