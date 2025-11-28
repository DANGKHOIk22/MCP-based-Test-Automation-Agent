type OllamaResponse = {
  response: string;
  [key: string]: any; // Cho phép các trường khác nếu cần
};

const getOllamaResponse = async (
  prompt: string,
  model: string = 'llama3.2:1b'
): Promise<string> => {
  try {
    const response = await fetch('http://192.168.92.22:11434/api/generate', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model,
        prompt,
        stream: false,
      }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data: OllamaResponse = await response.json();
    return data.response;
  } catch (error: any) {
    return `An error occurred: ${error.message}`;
  }
};

export default getOllamaResponse;
