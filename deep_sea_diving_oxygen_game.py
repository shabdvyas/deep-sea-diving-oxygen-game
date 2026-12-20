#!/usr/bin/env python3
"""
Deep Sea Diving Oxygen Game
===========================
Dive for sunken treasure while managing oxygen, depth pressure and ocean
currents. Deeper treasure is worth more — but every metre costs air, and
you must surface before the tank runs dry.

Author: Shabd Vyas — AI Engineer (https://shabdvyas.in)
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


@dataclass
class Treasure:
    name: str
    x_m: float
    depth_m: float
    value: int
    recovered: bool = False


@dataclass
class Diver:
    x_m: float = 0.0
    depth_m: float = 0.0
    oxygen: float = 100.0        # percent of tank
    score: int = 0
    carrying: list[str] = field(default_factory=list)
    alive: bool = True
    max_depth_m: float = 0.0

    def pressure_bar(self) -> float:
        return 1.0 + self.depth_m / 10.0

    def oxygen_burn(self, exertion: float) -> float:
        """Air use scales with pressure (depth) and effort."""
        return 0.14 * self.pressure_bar() * exertion

    def status(self) -> str:
        tank = "█" * int(self.oxygen / 5) + "░" * (20 - int(self.oxygen / 5))
        return (f"depth {self.depth_m:5.1f} m | x {self.x_m:6.1f} m | "
                f"O₂ [{tank}] {self.oxygen:4.0f}% | score {self.score}")


class Ocean:
    def __init__(self, seed: int = 21) -> None:
        self.rng = random.Random(seed)
        self.treasures = [
            Treasure("Brass Compass", 25, 18, 80),
            Treasure("Silver Coins", -40, 30, 150),
            Treasure("Pearl Necklace", 70, 45, 320),
            Treasure("Golden Idol", -95, 62, 650),
            Treasure("Sunken Crown", 130, 85, 1200),
            Treasure("Ancient Amphora", -150, 100, 1600),
        ]
        self.diver = Diver()
        self.time_s = 0.0

    def current_ms(self, depth_m: float) -> float:
        """Horizontal current: strong near surface, reversing deep down."""
        return 0.9 * math.cos(depth_m / 28.0)

    def move_toward(self, tx: float, tdepth: float, dt: float,
                    speed: float = 1.6) -> None:
        d = self.diver
        dx, dd = tx - d.x_m, tdepth - d.depth_m
        dist = math.hypot(dx, dd)
        if dist < 0.01:
            exertion = 0.7
        else:
            step = min(dist, speed * dt)
            d.x_m += dx / dist * step
            d.depth_m = max(0.0, d.depth_m + dd / dist * step)
            exertion = 1.0 + (0.5 if dd > 0 else 0.0)
        d.x_m += self.current_ms(d.depth_m) * dt * 0.35  # drift
        d.oxygen -= d.oxygen_burn(exertion) * dt
        d.max_depth_m = max(d.max_depth_m, d.depth_m)
        self.time_s += dt
        if d.oxygen <= 0:
            d.oxygen = 0.0
            d.alive = False

    def oxygen_needed_to_surface(self) -> float:
        """Rough air required to ascend safely from current depth."""
        ascent_s = self.diver.depth_m / 1.2
        avg_pressure = 1.0 + (self.diver.depth_m / 2) / 10.0
        return 0.14 * avg_pressure * ascent_s * 1.6 + 14.0  # + safety reserve

    def nearest_treasure(self) -> Treasure | None:
        remaining = [t for t in self.treasures if not t.recovered]
        if not remaining:
            return None
        d = self.diver
        return min(remaining,
                   key=lambda t: math.hypot(t.x_m - d.x_m, t.depth_m - d.depth_m))

    def dive(self) -> None:
        d = self.diver
        print("=" * 68)
        print("DEEP SEA DIVING — recover treasure, mind your oxygen!")
        print("=" * 68)
        for t in self.treasures:
            print(f"  🗺️  {t.name:<18} x={t.x_m:6.0f} m  depth={t.depth_m:3.0f} m  "
                  f"value {t.value}")
        dt = 2.0
        target: Treasure | None = None
        surfacing = False
        while d.alive and self.time_s < 2400:
            # Safety check: always keep enough air to get home.
            if not surfacing and d.oxygen <= self.oxygen_needed_to_surface() + 4:
                surfacing = True
                print(f"\n⚠️  Oxygen low ({d.oxygen:.0f}%) — aborting dive, surfacing!")
            if surfacing:
                self.move_toward(d.x_m, 0.0, dt, speed=1.6)  # straight up
                if d.depth_m <= 0.5:
                    d.depth_m = 0.0
                    break
            else:
                if target is None or target.recovered:
                    target = self.nearest_treasure()
                    if target is None:
                        surfacing = True
                        continue
                    print(f"\n🤿 Heading for {target.name} "
                          f"(depth {target.depth_m:.0f} m, value {target.value})")
                self.move_toward(target.x_m, target.depth_m, dt)
                if math.hypot(target.x_m - d.x_m,
                              target.depth_m - d.depth_m) < 3.0:
                    target.recovered = True
                    d.score += target.value
                    d.carrying.append(target.name)
                    print(f"💰 Recovered {target.name}! (+{target.value})  {d.status()}")
                    target = None
            if int(self.time_s) % 60 == 0:
                current = self.current_ms(d.depth_m)
                print(f"t={self.time_s / 60:4.1f} min | {d.status()} | "
                      f"current {current:+.2f} m/s")
        print("\n" + "=" * 68)
        if d.alive:
            print(f"🌊 Surfaced safely with {d.oxygen:.0f}% oxygen to spare.")
        else:
            print("💀 The tank ran dry in the deep...")
        recovered = [t.name for t in self.treasures if t.recovered]
        print(f"Treasure recovered ({len(recovered)}/{len(self.treasures)}): "
              f"{', '.join(recovered) or 'none'}")
        print(f"Final score: {d.score} | max depth {d.max_depth_m:.0f} m | "
              f"dive time {self.time_s / 60:.1f} min")


def main() -> None:
    Ocean(seed=21).dive()


if __name__ == "__main__":
    main()
