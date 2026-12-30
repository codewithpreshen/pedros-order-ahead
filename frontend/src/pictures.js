// Phone photos can be several megabytes. A menu picture only needs to be small,
// and small pictures use less of the customer's data.
const LONGEST_SIDE = 480;
const JPEG_QUALITY = 0.8;
const JPEG_PREFIX = "data:image/jpeg;base64,";

// Turns a chosen file into a small JPEG, as text that an <img> can show.
// Redrawing it also drops hidden details, such as where the photo was taken.
export async function shrinkPicture(file) {
  const photo = await createImageBitmap(file); // Fails if it isn't a picture.
  const scale = Math.min(1, LONGEST_SIDE / Math.max(photo.width, photo.height));

  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(photo.width * scale));
  canvas.height = Math.max(1, Math.round(photo.height * scale));

  const pen = canvas.getContext("2d");
  pen.fillStyle = "white"; // JPEGs can't be see-through.
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.drawImage(photo, 0, 0, canvas.width, canvas.height);
  photo.close();

  return canvas.toDataURL("image/jpeg", JPEG_QUALITY);
}

// The part the server needs, or null if this is a picture it already has.
export function getNewPictureData(picture) {
  return picture?.startsWith(JPEG_PREFIX)
    ? picture.slice(JPEG_PREFIX.length)
    : null;
}
