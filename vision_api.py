import os
from inference_sdk import InferenceHTTPClient
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Securely retrieve the API key
ROBOFLOW_API_KEY = os.getenv("ROBOFLOW_API_KEY")

CLIENT = InferenceHTTPClient(
    api_url="https://serverless.roboflow.com",
    api_key=ROBOFLOW_API_KEY
)

def get_image_description(image_path, model_id="identify-ao3hi/3"):
    """
    Infers objects in an image using the Roboflow API and returns a text description.

    Args:
        image_path (str): The path to the image file.
        model_id (str): The ID of the Roboflow model to use.

    Returns:
        str: A text description of the detected objects, or an error message.
    """
    if not os.path.exists(image_path):
        return f"Error: Image file not found at {image_path}"

    try:
        # Perform inference on the image
        result = CLIENT.infer(image_path, model_id=model_id)

        if not result["predictions"]:
            return "No objects were detected in the image."

        # Generate a human-readable description from the predictions
        descriptions = []
        for prediction in result["predictions"]:
            class_name = prediction.get("class")
            confidence = prediction.get("confidence")
            descriptions.append(f"{class_name} with {confidence:.2f} confidence")

        return f"The image contains the following objects: {', '.join(descriptions)}."

    except Exception as e:
        return f"An error occurred during API inference: {e}"

# Example of how to use the function locally for testing:
if __name__ == "__main__":
    # Ensure you have the image file in the specified path for local testing
    test_image_path = "data/gettyimages-459227773-612x612.jpg"
    description = get_image_description(test_image_path)
    print(description)