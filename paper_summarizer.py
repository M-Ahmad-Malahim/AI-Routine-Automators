#!/usr/bin/env python3
"""
Academic Paper Summarizer

This tool takes a long academic paper (as text or PDF) and creates a concise summary
with 5 bullet points highlighting the Core Concept, Key Arguments, and Conclusion.
"""

import sys
import re
import argparse
from typing import List, Optional
import PyPDF2  # Will be imported if needed
import fitz  # PyMuPDF, for better PDF handling


class PaperSummarizer:
    """
    A class to summarize academic papers into 5 bullet points.
    """

    def __init__(self):
        self.core_concept = ""
        self.key_arguments = []
        self.conclusion = ""
        self.other_points = []

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text from a PDF file.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            Extracted text from the PDF
        """
        text = ""
        try:
            # Try PyMuPDF first (better for complex layouts)
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text += page.get_text()
            doc.close()
        except Exception:
            # Fallback to PyPDF2
            try:
                with open(pdf_path, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    for page in reader.pages:
                        text += page.extract_text()
            except Exception as e:
                raise Exception(f"Could not extract text from PDF: {str(e)}")

        return text

    def preprocess_text(self, text: str) -> str:
        """
        Preprocess the text by cleaning and normalizing it.

        Args:
            text: Raw text to preprocess

        Returns:
            Cleaned and normalized text
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s\.\!\?\;\:,\-\n]', ' ', text)

        # Normalize whitespace
        text = ' '.join(text.split())

        return text

    def identify_core_concept(self, text: str) -> str:
        """
        Identify the core concept of the paper.

        Args:
            text: The paper text

        Returns:
            The core concept
        """
        # Look for introduction or abstract sections
        intro_patterns = [
            r'abstract[.:\s]+(.*?)(?=\n\n|1\.|introduction|method|results|$)',
            r'introduction[.:\s]+(.*?)(?=\n\n|\d+\.|method|results|$)',
            r'background[.:\s]+(.*?)(?=\n\n|\d+\.|method|results|$)',
        ]

        for pattern in intro_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                intro_text = match.group(1)[:500]  # First 500 chars
                sentences = re.split(r'[.!?]+', intro_text)
                # The first few sentences often contain the core concept
                if len(sentences) >= 2:
                    return '. '.join(sentences[:2]) + '.'

        # If no clear intro found, use the first paragraph
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        if paragraphs:
            first_para = paragraphs[0]
            sentences = re.split(r'[.!?]+', first_para)
            if len(sentences) >= 2:
                return '. '.join(sentences[:2]) + '.'

        return "Core concept could not be identified from the provided text."

    def extract_key_arguments(self, text: str) -> List[str]:
        """
        Extract key arguments from the paper.

        Args:
            text: The paper text

        Returns:
            List of key arguments
        """
        arguments = []

        # Look for sections that might contain arguments
        sections = re.split(r'\n\d+\.\s|\n\s*[A-Z][a-z]+\s*\n', text)

        # Look for method, results, discussion sections
        for section in sections:
            if len(section) < 100:  # Skip very short sections
                continue

            # Find sentences that might be key arguments
            sentences = re.split(r'[.!?]+', section)
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) > 50 and any(keyword in sentence.lower() for keyword in
                    ['demonstrate', 'show', 'prove', 'indicate', 'suggest', 'argue',
                     'evidence', 'result', 'finding', 'study', 'experiment']):
                    if sentence not in arguments and len(arguments) < 3:
                        arguments.append(sentence[:100] + "..." if len(sentence) > 100 else sentence)

        # If we didn't find enough arguments, look for numbered points
        if len(arguments) < 2:
            number_patterns = [
                r'\d+\.\s*(.*?)(?=\n|$)',
                r'\([a-zA-Z]\)\s*(.*?)(?=\n|$)',
                r'\*\s*(.*?)(?=\n|$)',
            ]

            for pattern in number_patterns:
                matches = re.findall(pattern, text)
                for match in matches:
                    match = match.strip()
                    if len(match) > 30 and match not in arguments and len(arguments) < 3:
                        arguments.append(match[:100] + "..." if len(match) > 100 else match)

        if not arguments:
            # Fallback: take sentences from the middle of the text
            words = text.split()
            mid_point = len(words) // 2
            mid_text = ' '.join(words[mid_point:mid_point+500])
            sentences = re.split(r'[.!?]+', mid_text)
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) > 50 and len(arguments) < 3:
                    arguments.append(sentence[:100] + "..." if len(sentence) > 100 else sentence)

        return arguments[:3]  # Return max 3 arguments

    def identify_conclusion(self, text: str) -> str:
        """
        Identify the conclusion of the paper.

        Args:
            text: The paper text

        Returns:
            The conclusion
        """
        # Look for conclusion section
        conclusion_patterns = [
            r'conclusion[.:\s]+(.*?)(?=\n\n|references|acknowledgment|$)',
            r'concluding remarks[.:\s]+(.*?)(?=\n\n|references|acknowledgment|$)',
            r'final(ly)?[.:\s]+(.*?)(?=\n\n|references|acknowledgment|$)',
        ]

        for pattern in conclusion_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                conclusion_text = match.group(1).strip()
                sentences = re.split(r'[.!?]+', conclusion_text)
                if len(sentences) >= 2:
                    return '. '.join(sentences[:2]) + '.'
                else:
                    return conclusion_text[:150] + "..." if len(conclusion_text) > 150 else conclusion_text

        # Look for the last substantial paragraph
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip() and len(p) > 50]
        if len(paragraphs) > 1:
            last_para = paragraphs[-1]
            sentences = re.split(r'[.!?]+', last_para)
            if len(sentences) >= 2:
                return '. '.join(sentences[:2]) + '.'
            else:
                return last_para[:150] + "..." if len(last_para) > 150 else last_para

        return "Conclusion could not be identified from the provided text."

    def generate_summary(self, text: str) -> List[str]:
        """
        Generate a 5-point summary of the paper.

        Args:
            text: The paper text

        Returns:
            List of 5 summary points
        """
        # Preprocess the text
        clean_text = self.preprocess_text(text)

        # Identify the core concept
        self.core_concept = self.identify_core_concept(clean_text)

        # Extract key arguments
        self.key_arguments = self.extract_key_arguments(clean_text)

        # Identify the conclusion
        self.conclusion = self.identify_conclusion(clean_text)

        # Generate the 5-point summary
        summary_points = []

        # Point 1: Core Concept
        summary_points.append(f"• Core Concept: {self.core_concept}")

        # Points 2-4: Key Arguments (up to 3)
        for i, argument in enumerate(self.key_arguments, 1):
            summary_points.append(f"• Key Argument {i}: {argument}")

        # If we have fewer than 4 points, add more arguments
        while len(summary_points) < 4 and len(self.key_arguments) < 3:
            # Add another key point from the text
            sentences = re.split(r'[.!?]+', clean_text)
            additional_args = []
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) > 50 and sentence not in self.key_arguments:
                    additional_args.append(sentence[:100] + "..." if len(sentence) > 100 else sentence)
                    if len(additional_args) == (4 - len(summary_points)):
                        break

            for arg in additional_args:
                summary_points.append(f"• Key Point: {arg}")
                if len(summary_points) >= 4:
                    break

        # Point 5: Conclusion
        summary_points.append(f"• Conclusion: {self.conclusion}")

        # Ensure we have exactly 5 points
        while len(summary_points) < 5:
            summary_points.append("• Additional insight: [Not identified in the provided text]")

        # Trim to exactly 5 points
        return summary_points[:5]

    def summarize(self, content: str, is_pdf: bool = False, file_path: str = "") -> List[str]:
        """
        Summarize the paper content.

        Args:
            content: The paper content (text or file path)
            is_pdf: Whether the content is a PDF file
            file_path: Path to the file if applicable

        Returns:
            List of 5 summary points
        """
        if is_pdf:
            text = self.extract_text_from_pdf(content)
        else:
            text = content

        return self.generate_summary(text)


def main():
    """
    Main function to run the paper summarizer.
    """
    parser = argparse.ArgumentParser(description='Academic Paper Summarizer')
    parser.add_argument('input', help='Text content or path to PDF file')
    parser.add_argument('-p', '--pdf', action='store_true', help='Input is a PDF file')
    parser.add_argument('-o', '--output', help='Output file for the summary (optional)')

    args = parser.parse_args()

    summarizer = PaperSummarizer()

    try:
        if args.pdf:
            summary_points = summarizer.summarize(args.input, is_pdf=True)
        else:
            # Check if input is a file path or direct text
            try:
                with open(args.input, 'r', encoding='utf-8') as file:
                    text_content = file.read()
                summary_points = summarizer.summarize(text_content)
            except FileNotFoundError:
                # Input is direct text
                summary_points = summarizer.summarize(args.input)

        # Format the output
        output = "PAPER SUMMARY\n"
        output += "="*50 + "\n\n"
        for i, point in enumerate(summary_points, 1):
            output += f"{i}. {point}\n\n"

        output += "="*50 + "\n"
        output += "Core Concept: Identified the main idea of the paper\n"
        output += "Key Arguments: Main supporting points/evidence\n"
        output += "Conclusion: Final thoughts/findings of the authors\n"

        # Print to console
        print(output)

        # Write to file if specified
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f"\nSummary saved to {args.output}")

    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()