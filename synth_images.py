import argparse
import random
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
DISTORTION_NAMES = ("rotate", "perspective", "blur", "exposure", "glare_noise")


def rotate_image(image, rng):
    angle = rng.uniform(-4.0, 4.0)
    return image.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False, fillcolor="white")


def perspective_coefficients(source_quad, destination_quad):
    matrix = []
    for (x, y), (u, v) in zip(destination_quad, source_quad):
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])

    rhs = [value for point in source_quad for value in point]
    for column in range(8):
        pivot = max(range(column, 8), key=lambda row: abs(matrix[row][column]))
        matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
        rhs[column], rhs[pivot] = rhs[pivot], rhs[column]

        pivot_value = matrix[column][column]
        if abs(pivot_value) < 1e-10:
            raise ValueError("Cannot calculate perspective coefficients")

        for index in range(column, 8):
            matrix[column][index] /= pivot_value
        rhs[column] /= pivot_value

        for row in range(8):
            if row == column:
                continue
            factor = matrix[row][column]
            for index in range(column, 8):
                matrix[row][index] -= factor * matrix[column][index]
            rhs[row] -= factor * rhs[column]

    return tuple(rhs)


def perspective_image(image, rng):
    width, height = image.size
    shift = rng.uniform(0.035, 0.09)

    if rng.choice((True, False)):
        destination_quad = (
            (width * shift, 0),
            (width * (1 - shift), 0),
            (width, height),
            (0, height),
        )
    else:
        destination_quad = (
            (0, 0),
            (width, height * shift),
            (width, height),
            (0, height * (1 - shift)),
        )

    source_quad = (
        (0, 0),
        (width, 0),
        (width, height),
        (0, height),
    )
    coefficients = perspective_coefficients(destination_quad, source_quad)
    return image.transform(
        image.size,
        Image.Transform.PERSPECTIVE,
        coefficients,
        resample=Image.Resampling.BICUBIC,
        fillcolor="white",
    )


def blur_image(image, rng, blur_min, blur_max):
    radius = rng.uniform(blur_min, blur_max)
    return image.filter(ImageFilter.GaussianBlur(radius=radius))


def exposure_image(image, rng):
    if rng.choice((True, False)):
        factor = rng.uniform(1.18, 1.45)
    else:
        factor = rng.uniform(0.55, 0.78)
    return ImageEnhance.Brightness(image).enhance(factor)


def glare_noise_image(image, rng):
    result = image.convert("RGB")
    width, height = result.size

    if rng.random() < 0.8:
        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)
        radius = int(min(width, height) * rng.uniform(0.12, 0.22))
        glare = Image.new("RGBA", result.size, (0, 0, 0, 0))
        from PIL import ImageDraw

        draw = ImageDraw.Draw(glare)
        for step in range(radius, 0, -max(1, radius // 12)):
            alpha = int(180 * (1 - step / radius))
            draw.ellipse(
                (x - step, y - step, x + step, y + step),
                fill=(255, 255, 220, alpha),
            )
        result = Image.alpha_composite(result.convert("RGBA"), glare).convert("RGB")

    noise = Image.effect_noise(result.size, rng.uniform(8, 20)).convert("L")
    noise_rgb = Image.merge(
        "RGB",
        (
            noise.point(lambda value: max(0, min(255, value))),
            noise.point(lambda value: max(0, min(255, value))),
            noise.point(lambda value: max(0, min(255, value))),
        ),
    )
    blended = Image.blend(result, noise_rgb, rng.uniform(0.04, 0.10))
    return blended


DISTORTIONS = {
    "rotate": rotate_image,
    "perspective": perspective_image,
    "exposure": exposure_image,
    "glare_noise": glare_noise_image,
}


def is_generated_name(path):
    stem = path.stem
    return any(stem.endswith("_" + name) for name in DISTORTION_NAMES)


def save_image(image, output_path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if image.mode not in ("RGB", "RGBA") and output_path.suffix.lower() in {".jpg", ".jpeg"}:
        image = image.convert("RGB")

    if output_path.suffix.lower() in {".jpg", ".jpeg"}:
        image.save(output_path, quality=92, optimize=True)
    else:
        image.save(output_path)


def augment_directory(input_dir, output_dir, seed, blur_min, blur_max):
    if not input_dir.is_dir():
        raise NotADirectoryError("Input directory does not exist: " + str(input_dir))

    rng = random.Random(seed)
    image_paths = sorted(
        path
        for path in input_dir.iterdir()
        if path.is_file()
        and path.suffix.lower() in IMAGE_EXTENSIONS
        and not is_generated_name(path)
    )

    if not image_paths:
        print("No source images found in " + str(input_dir), file=sys.stderr)
        return 0

    generated = 0
    for image_path in image_paths:
        with Image.open(image_path) as opened:
            image = opened.convert("RGB")

        for distortion_name in DISTORTION_NAMES:
            output_name = image_path.stem + "_" + distortion_name + image_path.suffix.lower()
            output_path = output_dir / output_name
            if distortion_name == "blur":
                augmented = blur_image(image, rng, blur_min, blur_max)
            else:
                augmented = DISTORTIONS[distortion_name](image, rng)
            save_image(augmented, output_path)
            generated += 1
            print(output_path)

    return generated


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate 5 distorted variants for every image in a test-set imgs directory."
    )
    parser.add_argument(
        "input_dir",
        nargs="?",
        type=Path,
        default=Path("test-set") / "imgs",
        help="Source image directory (default: test-set/imgs)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Destination directory (default: the input directory)",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument(
        "--blur-min",
        type=float,
        default=1.0,
        help="Minimum Gaussian blur radius (default: 1.0)",
    )
    parser.add_argument(
        "--blur-max",
        type=float,
        default=2.8,
        help="Maximum Gaussian blur radius (default: 2.8)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    if args.blur_min < 0 or args.blur_max < args.blur_min:
        print("Error: blur values must satisfy 0 <= blur-min <= blur-max", file=sys.stderr)
        return 1

    output_dir = args.output_dir if args.output_dir else args.input_dir
    try:
        generated = augment_directory(
            args.input_dir,
            output_dir,
            args.seed,
            args.blur_min,
            args.blur_max,
        )
    except (OSError, ValueError) as error:
        print("Error: " + str(error), file=sys.stderr)
        return 1

    print("Generated " + str(generated) + " images.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
