import { useState, useRef, ChangeEvent } from 'react';

export const useFileUpload = () => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setSelectedFile(file);
      console.log('Selected file:', file.name);
    }
  };

  const handleSendWithFile = async (text: string) => {
    if (selectedFile) {
      const reader = new FileReader();

      const fileContent = await new Promise<string | ArrayBuffer | null>((resolve) => {
        reader.onload = () => resolve(reader.result);
        reader.readAsDataURL(selectedFile);
      });

      const payload = {
        text: text || '',
        fileName: selectedFile.name,
        fileType: selectedFile.type,
        fileContent: fileContent,
      };

      setSelectedFile(null); // reset sau khi gửi
      return payload;
    }

    return { text }; // chỉ có text nếu không có file
  };

  const handleAttachClick = () => {
    fileInputRef.current?.click();
  };

  const renderFileInput = () => (
    <input
      type="file"
      ref={fileInputRef}
      style={{ display: 'none' }}
      onChange={handleFileChange}
      accept="
        image/*,
        application/pdf,
        application/msword,
        application/vnd.openxmlformats-officedocument.wordprocessingml.document,
        text/plain,
        text/javascript,
        text/jsx,
        text/typescript,
        text/tsx,
        text/html,
        text/css,
        application/json,
        text/x-python,
        text/x-java-source,
        text/x-c,
        text/x-c++,
        text/markdown,
        application/x-sh,
        application/x-yaml,
        application/xml,
        text/x-go,
        application/x-httpd-php,
        application/x-ruby
      "
    />
  );

  return {
    selectedFile,
    setSelectedFile,
    handleSendWithFile,
    handleAttachClick,
    renderFileInput,
  };
};
