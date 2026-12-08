from aiogram.fsm.state import State, StatesGroup


class ReceiptStates(StatesGroup):
    waiting = State()


class SupportStates(StatesGroup):
    waiting = State()


class AdminStates(StatesGroup):
    reject_reason = State()
    find_user = State()
    bc_content = State()
    bc_button = State()
    bc_segment = State()
