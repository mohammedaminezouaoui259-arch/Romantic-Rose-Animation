"""A rose blooms, releases its light, and gathers it into a beating heart.

Install with:  python -m pip install pygame
Run with:      python main.py
Press R to replay, Space to skip to the heart, or Escape to quit.
"""

import math
import random
import sys

import pygame
from pygame import gfxdraw


WIDTH = 960
HEIGHT = 720
FPS = 60
ROSE_CENTER = (WIDTH // 2, 300)
BLOOM_DURATION = 7.2
FORM_START = 8.0
HEART_CENTER = (WIDTH // 2, 330)
HEART_FORM_DURATION = 7.9

BLACK = (2, 1, 4)


def clamp(value, lower=0.0, upper=1.0):
	return max(lower, min(upper, value))


def smoothstep(value):
	value = clamp(value)
	return value * value * (3.0 - 2.0 * value)


def cubic_bezier(start, control_a, control_b, end, amount):
	inverse = 1.0 - amount
	return (
		inverse**3 * start[0]
		+ 3.0 * inverse**2 * amount * control_a[0]
		+ 3.0 * inverse * amount**2 * control_b[0]
		+ amount**3 * end[0],
		inverse**3 * start[1]
		+ 3.0 * inverse**2 * amount * control_a[1]
		+ 3.0 * inverse * amount**2 * control_b[1]
		+ amount**3 * end[1],
	)


def make_petal_shape(width, length, segments=14):
	points = []
	for step in range(segments + 1):
		amount = step / segments
		points.append(
			cubic_bezier(
				(0.0, 0.0),
				(-width * 0.60, -length * 0.22),
				(-width * 0.66, -length * 0.78),
				(-width * 0.10, -length),
				amount,
			)
		)
	for step in range(segments + 1):
		amount = step / segments
		points.append(
			cubic_bezier(
				(-width * 0.10, -length),
				(width * 0.24, -length * 0.96),
				(width * 0.63, -length * 0.55),
				(0.0, 0.0),
				amount,
			)
		)
	return points


def transform_points(points, origin, rotation, scale=1.0):
	cosine = math.cos(rotation)
	sine = math.sin(rotation)
	origin_x, origin_y = origin
	transformed = []
	for point_x, point_y in points:
		point_x *= scale
		point_y *= scale
		transformed.append(
			(
				round(origin_x + point_x * cosine - point_y * sine),
				round(origin_y + point_x * sine + point_y * cosine),
			)
		)
	return transformed


def draw_smooth_polygon(surface, points, color, outline=None):
	if len(points) < 3:
		return
	gfxdraw.filled_polygon(surface, points, color)
	gfxdraw.aapolygon(surface, points, outline or color)


def make_glow(radius, color, strength=1.0):
	diameter = radius * 2 + 2
	glow = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
	center = (diameter // 2, diameter // 2)
	for ring in range(radius, 0, -1):
		alpha = int(3 + 28 * (1.0 - ring / radius) ** 2)
		alpha = min(255, round(alpha * strength))
		pygame.draw.circle(glow, (*color, alpha), center, ring)
	pygame.draw.circle(glow, (*color, min(255, round(68 * strength))), center, max(1, radius // 4))
	return glow


def blit_center(surface, image, position, alpha=255):
	if alpha <= 0:
		return
	if alpha >= 255:
		surface.blit(image, (round(position[0] - image.get_width() / 2), round(position[1] - image.get_height() / 2)))
		return
	faded = image.copy()
	faded.set_alpha(round(alpha))
	surface.blit(faded, (round(position[0] - faded.get_width() / 2), round(position[1] - faded.get_height() / 2)))


def make_heart_targets(seed=29):
	generator = random.Random(seed)
	targets = []
	layers = (1.0, 0.84, 0.68, 0.52, 0.36, 0.20, 0.07)
	for layer_index, layer_scale in enumerate(layers):
		count = round(68 * math.sqrt(layer_scale))
		for point_index in range(count):
			theta = 2.0 * math.pi * point_index / count
			heart_x = 16.0 * math.sin(theta) ** 3
			heart_y = (
				13.0 * math.cos(theta)
				- 5.0 * math.cos(2.0 * theta)
				- 2.0 * math.cos(3.0 * theta)
				- math.cos(4.0 * theta)
			)
			heart_x += generator.uniform(-0.10, 0.10)
			heart_y += generator.uniform(-0.10, 0.10)
			targets.append(
				{
					"target": (
						HEART_CENTER[0] + heart_x * 9.1 * layer_scale,
						HEART_CENTER[1] - heart_y * 8.5 * layer_scale,
					),
					"delay": 5.45 * layer_index / (len(layers) - 1)
					+ 0.45 * point_index / count,
					"flight": generator.uniform(1.45, 2.0),
					"size": generator.uniform(2.0, 4.0) * (0.75 + 0.25 * layer_scale),
					"phase": generator.uniform(0.0, math.tau),
					"color": generator.choice(
						((255, 55, 82), (255, 91, 126), (235, 24, 57), (255, 133, 153))
					),
					"spark": generator.random() < 0.17,
				}
			)
	return targets


def draw_stem(surface, center, openness):
	start = (center[0], center[1] + 26)
	end = (center[0] + 9, HEIGHT + 12)
	control_a = (center[0] - 16, center[1] + 178)
	control_b = (center[0] + 31, center[1] + 306)
	stem_points = [
		cubic_bezier(start, control_a, control_b, end, step / 36)
		for step in range(37)
	]
	stem_points = [(round(point[0]), round(point[1])) for point in stem_points]
	pygame.draw.lines(surface, (21, 76, 43), False, stem_points, 13)
	pygame.draw.lines(surface, (59, 130, 71), False, stem_points, 3)

	leaf_appearance = smoothstep(openness * 1.35)
	leaf_specs = (
		((center[0] - 4, center[1] + 150), math.radians(56), 120, 46),
		((center[0] + 2, center[1] + 242), math.radians(-58), 112, 42),
	)
	for origin, angle, length, width in leaf_specs:
		leaf_points = transform_points(make_petal_shape(width, length), origin, angle, leaf_appearance)
		draw_smooth_polygon(surface, leaf_points, (27, 91, 48), (83, 155, 82))
		vein_start = origin
		vein_end = (
			origin[0] + math.sin(angle) * length * leaf_appearance,
			origin[1] - math.cos(angle) * length * leaf_appearance,
		)
		pygame.draw.aaline(surface, (117, 177, 96), vein_start, vein_end)


def draw_petal(surface, origin, angle, width, length, openness, base_color, edge_color):
	opening = smoothstep(openness)
	petal_width = width * (0.18 + 0.82 * opening)
	petal_length = length * (0.48 + 0.52 * opening)
	points = make_petal_shape(petal_width, petal_length)
	rotation = math.radians(angle)
	world_points = transform_points(points, origin, rotation)
	draw_smooth_polygon(surface, world_points, edge_color, (113, 13, 34))
	inner_points = transform_points(points, origin, rotation, 0.91)
	draw_smooth_polygon(surface, inner_points, base_color)

	highlight = (min(255, base_color[0] + 42), min(255, base_color[1] + 28), min(255, base_color[2] + 32))
	for side in (-1, 1):
		vein = transform_points(
			((0.0, -petal_length * 0.14), (side * petal_width * 0.13, -petal_length * 0.42), (side * petal_width * 0.10, -petal_length * 0.70)),
			origin,
			rotation,
		)
		pygame.draw.aalines(surface, highlight, False, vein)
	tip = transform_points(((0.0, -petal_length * 0.88), (petal_width * 0.06, -petal_length * 0.93)), origin, rotation)
	pygame.draw.aaline(surface, (255, 135, 155), tip[0], tip[1])


def draw_rose(surface, center, openness, time_seconds):
	draw_stem(surface, center, openness)
	halo_strength = 0.18 + 0.26 * smoothstep(openness)
	blit_center(surface, ROSE_GLOW, center, round(255 * halo_strength))

	petals = []
	layers = (
		(10, 54, 140, 52, 0.0, ((142, 14, 40), (190, 25, 57), (99, 7, 27))),
		(9, 36, 112, 38, 9.0, ((183, 18, 49), (224, 39, 72), (130, 8, 36))),
		(7, 18, 83, 25, 17.0, ((210, 30, 61), (245, 62, 93), (158, 12, 47))),
		(5, 4, 55, 14, 29.0, ((230, 45, 75), (255, 100, 120), (185, 22, 54))),
	)
	for layer_index, (count, radius, length, width, phase, palette) in enumerate(layers):
		layer_open = smoothstep(clamp(openness * (1.0 + layer_index * 0.10) - layer_index * 0.035))
		for petal_index in range(count):
			angle = phase + petal_index * 360.0 / count
			sway = math.sin(time_seconds * 0.8 + petal_index * 1.7 + layer_index) * 1.4 * layer_open
			radial_distance = radius * (0.12 + 0.88 * layer_open)
			petal_center = (
				center[0] + math.sin(math.radians(angle)) * radial_distance,
				center[1] - math.cos(math.radians(angle)) * radial_distance,
			)
			color = palette[petal_index % len(palette)]
			petals.append((layer_index, petal_index, petal_center, angle + sway, width, length, layer_open, color, palette[2]))

	for _, _, origin, angle, width, length, layer_open, color, edge_color in petals:
		draw_petal(surface, origin, angle, width, length, layer_open, color, edge_color)

	center_radius = round(13 + 8 * smoothstep(openness))
	pygame.draw.circle(surface, (91, 13, 34), center, center_radius + 5)
	pygame.draw.circle(surface, (255, 74, 99), center, center_radius)
	pygame.draw.circle(surface, (255, 172, 155), (center[0] - 3, center[1] - 4), max(2, center_radius // 3))
	for seed_index in range(11):
		theta = seed_index * math.tau / 11 + time_seconds * 0.035
		seed_position = (
			round(center[0] + math.cos(theta) * center_radius * 0.62),
			round(center[1] + math.sin(theta) * center_radius * 0.62),
		)
		pygame.draw.circle(surface, (255, 207, 132), seed_position, 1)


def heart_position(target, progress, time_seconds):
	source_x = ROSE_CENTER[0] + math.sin(target[0] * 0.037) * 4.0
	source_y = ROSE_CENTER[1] + math.cos(target[1] * 0.029) * 4.0
	eased = smoothstep(progress)
	pulse = 1.0 + 0.035 * math.sin((time_seconds - HEART_FORM_DURATION) * 2.8) if progress >= 1.0 else 1.0
	destination_x = HEART_CENTER[0] + (target[0] - HEART_CENTER[0]) * pulse
	destination_y = HEART_CENTER[1] + (target[1] - HEART_CENTER[1]) * pulse
	arc = -34.0 * math.sin(math.pi * eased)
	return (
		source_x + (destination_x - source_x) * eased,
		source_y + (destination_y - source_y) * eased + arc,
	)


def draw_sparkle(surface, position, size, alpha, color):
	if alpha <= 0:
		return
	center_x, center_y = round(position[0]), round(position[1])
	bright = tuple(round(channel * alpha) for channel in color)
	pygame.draw.line(surface, bright, (center_x - size, center_y), (center_x + size, center_y), 1)
	pygame.draw.line(surface, bright, (center_x, center_y - size), (center_x, center_y + size), 1)
	if size >= 4:
		pygame.draw.line(surface, (*bright[:3],), (center_x - size // 2, center_y - size // 2), (center_x + size // 2, center_y + size // 2), 1)


def create_ambient_sparkles(seed=74):
	generator = random.Random(seed)
	sparkles = []
	for _ in range(76):
		sparkles.append(
			{
				"x": generator.uniform(90, WIDTH - 90),
				"y": generator.uniform(60, HEIGHT - 60),
				"phase": generator.uniform(0.0, math.tau),
				"size": generator.choice((1, 2, 3)),
				"speed": generator.uniform(0.3, 1.3),
			}
		)
	return sparkles


def main():
	global ROSE_GLOW
	pygame.init()
	pygame.display.set_caption("A Rose, Then a Heart")
	screen = pygame.display.set_mode((WIDTH, HEIGHT))
	clock = pygame.time.Clock()
	rose_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
	ROSE_GLOW = make_glow(112, (255, 25, 75), 0.8)
	particle_glow = make_glow(13, (255, 61, 104), 1.3)
	heart_glow = make_glow(205, (235, 13, 57), 0.95)
	targets = make_heart_targets()
	ambient_sparkles = create_ambient_sparkles()
	elapsed = 0.0
	running = True
	background = pygame.Surface((WIDTH, HEIGHT))
	background.fill(BLACK)
	random_generator = random.Random(17)
	for _ in range(42):
		star_x = random_generator.randrange(WIDTH)
		star_y = random_generator.randrange(HEIGHT)
		star_value = random_generator.randrange(14, 39)
		pygame.draw.circle(background, (star_value, star_value // 2, star_value), (star_x, star_y), 1)

	while running:
		delta_time = min(clock.tick(FPS) / 1000.0, 0.05)
		elapsed += delta_time
		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				running = False
			elif event.type == pygame.KEYDOWN:
				if event.key == pygame.K_ESCAPE:
					running = False
				elif event.key == pygame.K_r:
					elapsed = 0.0
				elif event.key == pygame.K_SPACE:
					elapsed = FORM_START

		screen.blit(background, (0, 0))
		form_time = elapsed - FORM_START
		rose_fade = 255 * (1.0 - 0.88 * smoothstep(form_time / 5.6))
		rose_layer.fill((0, 0, 0, 0))
		bloom = smoothstep(elapsed / BLOOM_DURATION)
		draw_rose(rose_layer, ROSE_CENTER, bloom, elapsed)
		rose_layer.set_alpha(round(rose_fade))
		screen.blit(rose_layer, (0, 0))

		for sparkle in ambient_sparkles:
			twinkle = 0.12 + 0.55 * (0.5 + 0.5 * math.sin(elapsed * sparkle["speed"] + sparkle["phase"]))
			draw_sparkle(screen, (sparkle["x"], sparkle["y"]), sparkle["size"], twinkle, (255, 160, 184))

		if form_time >= -0.8:
			center_breath = 0.55 + 0.45 * math.sin(max(0.0, form_time) * 2.2) ** 2
			blit_center(screen, particle_glow, ROSE_CENTER, round(255 * center_breath))
			pygame.draw.circle(screen, (255, 150, 172), ROSE_CENTER, 3)

		if form_time >= 0.0:
			completion = clamp((form_time - HEART_FORM_DURATION) / 0.6)
			if completion > 0.0:
				heart_pulse = 1.0 + 0.035 * math.sin(max(0.0, form_time - HEART_FORM_DURATION) * 2.8)
				blit_center(screen, heart_glow, HEART_CENTER, round(255 * (0.60 + 0.22 * math.sin(form_time * 2.8) ** 2)))
				for target_data in targets:
					target_x, target_y = target_data["target"]
					pulse_position = (
						HEART_CENTER[0] + (target_x - HEART_CENTER[0]) * heart_pulse,
						HEART_CENTER[1] + (target_y - HEART_CENTER[1]) * heart_pulse,
					)
					if target_data["spark"]:
						pygame.draw.circle(screen, (255, 196, 208), (round(pulse_position[0]), round(pulse_position[1])), 1)

			for target_data in targets:
				particle_progress = clamp((form_time - target_data["delay"]) / target_data["flight"])
				if particle_progress <= 0.0:
					continue
				position = heart_position(target_data["target"], particle_progress, form_time)
				particle_size = target_data["size"]
				blit_center(screen, particle_glow, position, 205 if particle_progress < 1.0 else 150)
				pygame.draw.circle(
					screen,
					target_data["color"],
					(round(position[0]), round(position[1])),
					max(1, round(particle_size)),
				)
				if target_data["spark"] and particle_progress < 0.96:
					draw_sparkle(screen, position, 3, 0.55, (255, 170, 191))

		pygame.display.flip()

	pygame.quit()
	return 0


if __name__ == "__main__":
	sys.exit(main())
