import bpy
import pandas as pd
import math
import os
import random

# === SETTINGS ===
script_dir = os.path.dirname(bpy.data.filepath)
csv_path = os.path.join(script_dir, "combined_population_by_year.csv")
seconds_per_year = 2
fps = bpy.context.scene.render.fps
frames_per_year = int(seconds_per_year * fps)

bar_width = 0.5
bar_spacing = 1.0
max_bar_height = 10.0
curve_smoothness = 5  # frames within each year transition
text_front_offset = -1.7  # how far in front (Y-axis) the label should be
text_front_offset_population = -2.7
text_height = 0.1  # to avoid clipping with floor


def assign_random_material(obj):
    mat = bpy.data.materials.new(name=f"Mat_{obj.name}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")

    if bsdf:
        r = random.random()
        g = random.random()
        b = random.random()
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1)

    obj.data.materials.clear()
    obj.data.materials.append(mat)

def assign_black_material(obj):
    mat = bpy.data.materials.new(name="BlackText")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)

    obj.data.materials.clear()
    obj.data.materials.append(mat)

def assign_blue_material(obj):
    mat = bpy.data.materials.new(name="BlueText")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0, 0, 1, 1)

    obj.data.materials.clear()
    obj.data.materials.append(mat)

# === CLEANUP ===
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# === LOAD CSV ===
print(" Reading from:", csv_path)
df = pd.read_csv(csv_path)
df.dropna(subset=["Year", "Population", "Country"], inplace=True)

# Normalize population
max_population = df["Population"].max()
df["Normalized"] = df["Population"] / max_population * max_bar_height

# Group data by year
data_by_year = {}
for year in sorted(df["Year"].unique()):
    year_data = df[df["Year"] == year].sort_values("Population", ascending=False)
    data_by_year[int(year)] = [
        {
            "country": row["Country"],
            "normalized": row["Normalized"],
        }
        for _, row in year_data.iterrows()
    ]

# === CREATE BARS + LABELS ===
cubes = {}
labels = {}  


first_year = list(data_by_year.keys())[0]
for rank, entry in enumerate(data_by_year[first_year]):
    country = entry["country"]
    norm_height = entry["normalized"]
    x = rank * (bar_width + bar_spacing)
    z = norm_height / 2

    # Create cube
    bpy.ops.mesh.primitive_cube_add(size=1)
    cube = bpy.context.active_object
    cube.name = country
    cube.scale = (bar_width, bar_width, norm_height)
    cube.location = (x, 0, z)
    cubes[country] = cube

    assign_random_material(cube)

    # Create label (text object)
    bpy.ops.object.text_add(location=(x, text_front_offset, -0.5))
    text_obj = bpy.context.active_object
    text_obj.data.body = country
    text_obj.scale = (0.4, 0.4, 0.4)
    text_obj.rotation_euler=(math.radians(90),0,0)
    text_obj.name = f"{country}_label"
    labels[country] = text_obj

    assign_black_material(text_obj)


# === INTERPOLATED MOTION FUNCTION ===
def curved_position(start_x, end_x, step, total_steps, curve_height=0.5):
    """Arc movement for cube that changes rank"""
    t = step / total_steps
    x = (1 - t) * start_x + t * end_x
    y = math.sin(math.pi * t) * curve_height
    return x, y

# === ANIMATION ===
years = list(data_by_year.keys())

for i in range(len(years) - 1):
    year_start = years[i]
    year_end = years[i + 1]
    frame_start = i * frames_per_year
    frame_end = (i + 1) * frames_per_year

    start_data = {d["country"]: d for d in data_by_year[year_start]}
    end_data = {d["country"]: d for d in data_by_year[year_end]}

    country_list_start = [d["country"] for d in data_by_year[year_start]]
    country_list_end = [d["country"] for d in data_by_year[year_end]]

    for country in start_data:
        if country not in end_data:
            continue

        cube = cubes.get(country)
        if not cube:
            continue

        label = labels.get(country)

        

        start_rank = country_list_start.index(country)
        end_rank = country_list_end.index(country)

        start_x = start_rank * (bar_width + bar_spacing)
        end_x = end_rank * (bar_width + bar_spacing)

        start_z = start_data[country]["normalized"]
        end_z = end_data[country]["normalized"]

        for step in range(curve_smoothness + 1):
            t = step / curve_smoothness
            frame = int(frame_start + t * (frame_end - frame_start))

            # Interpolate height
            height = (1 - t) * start_z + t * end_z
            z_pos = height / 2

            # If rank changes, apply arc motion
            if start_x != end_x:
                x, y = curved_position(start_x, end_x, step, curve_smoothness)
            else:
                x, y = start_x, 0

            label = labels.get(country)
            if label:
                label.location = (x, y + text_front_offset, 0)
                label.keyframe_insert(data_path="location", frame=frame)


            cube.location = (x, y, z_pos)
            cube.scale = (bar_width, bar_width, height)
            cube.keyframe_insert(data_path="location", frame=frame)
            cube.keyframe_insert(data_path="scale", frame=frame)

# === SMOOTH INTERPOLATION ===
for obj in bpy.data.objects:
    if obj.animation_data and obj.animation_data.action:
        for fcurve in obj.animation_data.action.fcurves:
            for kf in fcurve.keyframe_points:
                kf.interpolation = 'BEZIER'

print("✅ Animation with proper label and arc movement done!")
