
import pandas as pd
import chromadb

from google import genai

from config import (
    GEMINI_API_KEY,
    EMBEDDING_MODEL,
    EXCEL_FILE,
    CHROMA_DIR,
    COLLECTION_NAME
)


# ------------------------------------------
# 1. INITIALIZE GEMINI
# ------------------------------------------

client = genai.Client(
    api_key=GEMINI_API_KEY
)


# ------------------------------------------
# 2. READ ALL EXCEL SHEETS
# ------------------------------------------

def load_excel_data():

    sheets = pd.read_excel(
        EXCEL_FILE,
        sheet_name=None
    )

    required_sheets = [
        "Financial Analysis",
        "Company Summary",
        "Year-wise Summary"
    ]

    for sheet in required_sheets:

        if sheet not in sheets:
            raise ValueError(
                f"Missing Excel sheet: {sheet}"
            )

    print("Excel workbook loaded successfully.")

    return sheets


# ------------------------------------------
# 3. CONVERT EXCEL ROWS INTO DOCUMENTS
# ------------------------------------------

def create_documents(sheets):

    documents = []
    metadatas = []
    ids = []

    for sheet_name, dataframe in sheets.items():

        print(f"Processing sheet: {sheet_name}")

        for index, row in dataframe.iterrows():

            # Convert row into readable text.
            content = [
                f"Source Sheet: {sheet_name}"
            ]

            metadata = {
                "sheet": sheet_name,
                "document_type": "financial_record",
                "company": "All companies",
                "fiscal_year": 0,
                "source_file": EXCEL_FILE.name
            }

            for column, value in row.items():

                if pd.isna(value):
                    value = "Not available"

                elif isinstance(value, float):
                    value = round(value, 4)

                content.append(
                    f"{column}: {value}"
                )

                # Extract metadata.
                if column == "Company":
                    metadata["company"] = str(value)

                if column == "Fiscal Year":
                    metadata["fiscal_year"] = int(value)

            # Identify document type.
            if sheet_name == "Financial Analysis":
                metadata["document_type"] = "financial_record"

            elif sheet_name == "Company Summary":
                metadata["document_type"] = "company_summary"

            elif sheet_name == "Year-wise Summary":
                metadata["document_type"] = "year_summary"

            document = "\n".join(content)

            documents.append(document)
            metadatas.append(metadata)

            ids.append(
                f"doc_{len(ids) + 1}"
            )

    return documents, metadatas, ids


# ------------------------------------------
# 4. GENERATE GEMINI EMBEDDINGS
# ------------------------------------------

def generate_embeddings(documents):

    embeddings = []

    batch_size = 20

    for start in range(0, len(documents), batch_size):

        batch = documents[start:start + batch_size]

        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=batch
        )

        batch_embeddings = [
            item.values
            for item in response.embeddings
        ]

        embeddings.extend(batch_embeddings)

        print(
            f"Embedded {len(embeddings)} "
            f"out of {len(documents)} documents."
        )

    return embeddings


# ------------------------------------------
# 5. STORE DOCUMENTS IN CHROMADB
# ------------------------------------------

def store_in_chromadb(
    documents,
    metadatas,
    ids,
    embeddings
):

    chroma_client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    # Rebuild the collection when ingestion is run.
    try:
        chroma_client.delete_collection(
            name=COLLECTION_NAME
        )
    except Exception:
        pass

    collection = chroma_client.create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "SEC financial analysis records"
        }
    )

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings
    )

    print("\nChromaDB storage completed.")

    print(
        "Total documents stored:",
        collection.count()
    )


# ------------------------------------------
# 6. MAIN EXECUTION
# ------------------------------------------

def main():

    print("\nStarting Excel ingestion...")

    sheets = load_excel_data()

    documents, metadatas, ids = create_documents(
        sheets
    )

    print("\nTotal documents created:", len(documents))

    embeddings = generate_embeddings(
        documents
    )

    store_in_chromadb(
        documents,
        metadatas,
        ids,
        embeddings
    )

    print("\nINGESTION COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
