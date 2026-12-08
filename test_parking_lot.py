"""Unit test cho PHẦN B (REQ-06 đến REQ-12): lớp ParkingLot có state."""
from datetime import datetime, timedelta
import pytest

from parking_app import ParkingLot

TIME_IN = datetime(2026, 3, 1, 8, 0, 0)


class ParkingLotCase:
    """Setup/Teardown dùng chung: mỗi test nhận một bãi giữ xe MỚI để bảo đảm test isolation."""

    def setup_method(self):
        self.lot = ParkingLot(capacity=3)

    def teardown_method(self):
        self.lot.inside.clear()
        self.lot.debts.clear()
        self.lot.blacklist.clear()


class TestReq06CanEnter(ParkingLotCase):
    """REQ-06: Được vào khi biển số hợp lệ, không blacklist, nợ DƯỚI 100.000đ; ngược lại check-in báo NOT_ALLOWED."""

    def test_positive_valid_clean_plate_can_enter(self):
        assert self.lot.can_enter("59A-12345") is True

    def test_negative_invalid_plate_cannot_enter(self):
        assert self.lot.can_enter("59a-12345") is False

    def test_negative_blacklisted_plate_cannot_enter(self):
        self.lot.blacklist.add("59A-12345")
        assert self.lot.can_enter("59A-12345") is False

    def test_negative_not_allowed_check_in_raises_and_keeps_state(self):
        self.lot.blacklist.add("59A-12345")
        with pytest.raises(ValueError, match="NOT_ALLOWED"):
            self.lot.check_in("59A-12345", "CAR", TIME_IN)
        assert self.lot.occupied == 0
        assert self.lot.inside == {}

    @pytest.mark.parametrize("debt, expected", [
        (0, True),
        (99_999, True),     # dưới 100.000đ -> được vào
        (100_000, False),   # đúng 100.000đ -> không được vào
        (100_001, False),   # trên 100.000đ -> không được vào
    ])
    def test_edge_debt_around_100000(self, debt, expected):
        self.lot.debts["59A-12345"] = debt
        assert self.lot.can_enter("59A-12345") is expected


class TestReq04CheckInVehicle(ParkingLotCase):
    """REQ-04 (bổ sung cho check-in): loại xe không hợp lệ khi check-in báo INVALID_VEHICLE và giữ nguyên state."""

    def test_negative_check_in_invalid_vehicle_raises_and_keeps_state(self):
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            self.lot.check_in("59A-12345", "TRUCK", TIME_IN)
        assert self.lot.occupied == 0
        assert self.lot.inside == {}


class TestReq07CheckInSuccess(ParkingLotCase):
    """REQ-07: Check-in thành công: ghi nhận xe, số xe trong bãi tăng 1."""

    def test_positive_check_in_records_vehicle_and_increases_occupied(self):
        # Arrange
        plate = "59A-12345"
        # Act
        self.lot.check_in(plate, "MOTORBIKE", TIME_IN)
        # Assert
        assert self.lot.occupied == 1
        assert self.lot.inside[plate] == ("MOTORBIKE", TIME_IN)

    def test_edge_check_in_last_available_slot_succeeds(self):
        self.lot.check_in("59A-00001", "MOTORBIKE", TIME_IN)
        self.lot.check_in("59A-00002", "CAR", TIME_IN)
        self.lot.check_in("59A-00003", "MOTORBIKE", TIME_IN)
        assert self.lot.occupied == 3
        assert len(self.lot.inside) == 3


class TestReq08LotFull(ParkingLotCase):
    """REQ-08: Bãi đầy báo LOT_FULL; dữ liệu không đổi."""

    def test_negative_check_in_when_full_raises_and_keeps_state(self):
        self.lot.check_in("59A-00001", "MOTORBIKE", TIME_IN)
        self.lot.check_in("59A-00002", "CAR", TIME_IN)
        self.lot.check_in("59A-00003", "MOTORBIKE", TIME_IN)
        snapshot_inside = dict(self.lot.inside)

        with pytest.raises(ValueError, match="LOT_FULL"):
            self.lot.check_in("59A-00004", "CAR", TIME_IN)

        assert self.lot.occupied == 3
        assert self.lot.inside == snapshot_inside

    def test_edge_single_slot_lot_rejects_second_vehicle(self):
        small_lot = ParkingLot(capacity=1)
        small_lot.check_in("59A-00001", "CAR", TIME_IN)
        with pytest.raises(ValueError, match="LOT_FULL"):
            small_lot.check_in("59A-00002", "CAR", TIME_IN)
        assert small_lot.occupied == 1


class TestReq09AlreadyInside(ParkingLotCase):
    """REQ-09: Xe đang ở trong bãi check-in lại báo ALREADY_INSIDE; số xe không đổi."""

    def setup_method(self):
        super().setup_method()
        self.lot.check_in("59A-12345", "CAR", TIME_IN)

    def test_negative_duplicate_check_in_raises_already_inside(self):
        with pytest.raises(ValueError, match="ALREADY_INSIDE"):
            self.lot.check_in("59A-12345", "CAR", TIME_IN + timedelta(minutes=10))

    def test_negative_duplicate_check_in_keeps_occupied_unchanged(self):
        with pytest.raises(ValueError):
            self.lot.check_in("59A-12345", "CAR", TIME_IN + timedelta(minutes=10))
        assert self.lot.occupied == 1
        assert self.lot.inside == {"59A-12345": ("CAR", TIME_IN)}


class TestReq10CheckOut(ParkingLotCase):
    """REQ-10: Check-out: trả về phí, số xe giảm 1, xóa xe khỏi bãi, doanh thu CỘNG DỒN."""

    def setup_method(self):
        super().setup_method()
        self.lot.check_in("59A-11111", "MOTORBIKE", TIME_IN)
        self.lot.check_in("59A-22222", "CAR", TIME_IN)

    def test_positive_check_out_returns_fee_and_updates_state(self):
        # Arrange: gửi MOTORBIKE 4 giờ 30 phút (làm tròn lên 5 giờ) -> 5.000 + 2.000 = 7.000đ
        time_out = TIME_IN + timedelta(hours=4, minutes=30)
        # Act
        fee = self.lot.check_out("59A-11111", time_out)
        # Assert
        assert fee == 7_000
        assert self.lot.occupied == 1
        assert "59A-11111" not in self.lot.inside
        assert self.lot.revenue == 7_000

    def test_positive_revenue_accumulates_across_check_outs(self):
        # Xe 1: MOTORBIKE 1 giờ 30 phút (2 giờ) -> 5.000đ
        fee1 = self.lot.check_out("59A-11111", TIME_IN + timedelta(hours=1, minutes=30))
        # Xe 2: CAR 2 giờ 30 phút (3 giờ) -> 30.000đ
        fee2 = self.lot.check_out("59A-22222", TIME_IN + timedelta(hours=2, minutes=30))
        assert fee1 == 5_000
        assert fee2 == 30_000
        assert self.lot.revenue == 35_000
        assert self.lot.occupied == 0
        assert self.lot.inside == {}

    def test_edge_last_vehicle_check_out_empties_lot(self):
        self.lot.check_out("59A-11111", TIME_IN + timedelta(minutes=30))
        fee = self.lot.check_out("59A-22222", TIME_IN + timedelta(minutes=45))
        assert fee == 20_000
        assert self.lot.occupied == 0
        assert self.lot.inside == {}


class TestReq11CheckOutNotInside(ParkingLotCase):
    """REQ-11: Check-out xe không có trong bãi báo NOT_INSIDE."""

    def test_negative_check_out_absent_plate_raises(self):
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out("59A-99999", TIME_IN + timedelta(hours=1))
        assert self.lot.occupied == 0
        assert self.lot.revenue == 0

    def test_negative_second_check_out_raises(self):
        self.lot.check_in("59A-12345", "MOTORBIKE", TIME_IN)
        self.lot.check_out("59A-12345", TIME_IN + timedelta(hours=1))
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out("59A-12345", TIME_IN + timedelta(hours=2))


class TestReq12LostTicket(ParkingLotCase):
    """REQ-12: Mất vé: cộng phụ thu 50.000đ vào phí VÀ vào doanh thu."""

    def setup_method(self):
        super().setup_method()
        self.lot.check_in("59A-12345", "MOTORBIKE", TIME_IN)

    def test_positive_lost_ticket_adds_50000_to_fee_and_revenue(self):
        # Arrange: MOTORBIKE 1 giờ 30 phút (2 giờ -> 5.000đ) + mất vé (50.000đ) = 55.000đ
        time_out = TIME_IN + timedelta(hours=1, minutes=30)
        # Act
        fee = self.lot.check_out("59A-12345", time_out, lost_ticket=True)
        # Assert
        assert fee == 55_000
        assert self.lot.revenue == 55_000
        assert self.lot.occupied == 0
        assert "59A-12345" not in self.lot.inside

    def test_edge_lost_ticket_still_adds_50000_on_top_of_capped_fee(self):
        self.lot.check_in("59A-88888", "CAR", TIME_IN)
        # CAR 24 giờ 30 phút (25 giờ -> chạm trần 200.000đ) + mất vé 50.000đ = 250.000đ
        fee = self.lot.check_out("59A-88888", TIME_IN + timedelta(hours=24, minutes=30), lost_ticket=True)
        assert fee == 250_000
        assert self.lot.revenue == 250_000
