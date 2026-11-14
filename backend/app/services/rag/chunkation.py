from typing import Optional

def chunk_text(chunk_size: int, chunk_overlap: int, text: str) -> list[dict]:
    
    """Split text into overlapping chunks for RAG processing."""
    chunks = []
    start = 0
    chunk_id = 0
    
    while start < len(text):
        # Calculate initial end position
        end = start + chunk_size
        
        # Try to break at sentence or word boundary
        if end < len(text):
            # Look for sentence endings
            sentence_ends = ['.', '!', '?', '\n\n']
            best_break = end
            
            # Search backwards for sentence ending
            for i in range(end, max(start + chunk_size - 100, start), -1):
                if i < len(text) and text[i] in sentence_ends:
                    best_break = i + 1
                    break
            
            # If no sentence break found, try word boundary
            if best_break == end:
                for i in range(end, max(start + chunk_size - 50, start), -1):
                    if i < len(text) and text[i].isspace():
                        best_break = i
                        break
            
            end = best_break
        
        # Extract chunk
        chunk_text = text[start:end].strip()
        
        if chunk_text:  # Only add non-empty chunks
            chunks.append({
                'chunk_id': chunk_id,
                'text': chunk_text,
                'start_char': start,
                'end_char': end,
                'chunk_length': len(chunk_text)
            })
            chunk_id += 1
        
        # Move start position with overlap
        start = end - chunk_overlap if end < len(text) else end
        
    return chunks


def post_chunk(post_title: str, post_content: Optional[str]):
    text = f"{post_title}\n\n{post_content or ''}"

    chunks = chunk_text(
        chunk_size=1000,
        chunk_overlap=120,
        text=text
    )

    return chunks


def comment_chunk(comment: str):

    chunks = chunk_text(
        chunk_size=1000,
        chunk_overlap=120,
        text=comment or ""
    )

    return chunks



