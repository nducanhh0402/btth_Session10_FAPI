from fastapi import FastAPI, status, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from typing import List

# ==============================================================================
# CONFIGURATION & DATABASE CONNECTIVITY
# ==============================================================================
DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ==============================================================================
# DATABASE MODEL
# ==============================================================================
class ShipmentModel(Base):
    __tablename__ = "shipments"
    id = Column(Integer, primary_key=True)
    tracking_number = Column(String(50), unique=True, nullable=False)
    status = Column(String(50), default="PREPARING")


# Tự động tạo bảng nếu chưa tồn tại trong Database
Base.metadata.create_all(bind=engine)


# ==============================================================================
# PYDANTIC SCHEMAS (Data Validation)
# ==============================================================================
class ShipmentCreate(BaseModel):
    tracking_number: str

    class Config:
        from_attributes = True


class ShipmentResponse(BaseModel):
    id: int
    tracking_number: str
    status: str

    class Config:
        from_attributes = True


# ==============================================================================
# DEPENDENCY (Database Session Management)
# ==============================================================================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Initialize FastAPI App
app = FastAPI(title="Shipping Shipment Management API")


# ==============================================================================
# API ENDPOINTS
# ==============================================================================

### Chức năng 1: Đăng ký mã vận đơn mới
@app.post(
    "/shipments",
    response_model=ShipmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Đăng ký mã vận đơn mới"
)
def create_shipment(shipment_in: ShipmentCreate, db: Session = Depends(get_db)):
    # 1. Kiểm tra trùng lặp bản ghi dưới database bằng .filter().first()
    existing_shipment = db.query(ShipmentModel).filter(
        ShipmentModel.tracking_number == shipment_in.tracking_number
    ).first()
    
    # Nếu đã tồn tại, chặn bẫy dữ liệu và trả về lỗi 400
    if existing_shipment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã vận đơn này đã được khởi tạo trước đó"
        )
    
    # 2. Nếu chưa tồn tại, khởi tạo đối tượng model mới
    new_shipment = ShipmentModel(tracking_number=shipment_in.tracking_number)
    
    # 3. Thực thi thêm, lưu transaction vĩnh viễn và đồng bộ dữ liệu
    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment) # Load lại dữ liệu từ DB để lấy id tự sinh
    
    return new_shipment


### Chức năng 2: Lấy danh sách tất cả mã vận đơn
@app.get(
    "/shipments",
    response_model=List[ShipmentResponse],
    status_code=status.HTTP_200_OK,
    summary="Lấy danh sách tất cả mã vận đơn"
)
def get_all_shipments(db: Session = Depends(get_db)):
    # Sử dụng .all() để lấy toàn bộ danh sách dữ liệu từ database
    shipments = db.query(ShipmentModel).all()
    return shipments