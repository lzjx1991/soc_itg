class uart0_CTRL_reg extends uvm_reg;
  `uvm_object_utils(uart0_CTRL_reg)
  rand uvm_reg_field EN;
  rand uvm_reg_field BAUD;
  function new(string name = "uart0_CTRL_reg");
    super.new(name, 32, UVM_NO_COVERAGE);
  endfunction
  virtual function void build();
    EN = uvm_reg_field::type_id::create("EN");
    EN.configure(this, 1, 0, "RW", 0, 0, 1, 1, 0);
    BAUD = uvm_reg_field::type_id::create("BAUD");
    BAUD.configure(this, 8, 8, "RW", 0, 0, 1, 1, 0);
  endfunction
endclass

class uart0_DATA_reg extends uvm_reg;
  `uvm_object_utils(uart0_DATA_reg)
  rand uvm_reg_field RX;
  function new(string name = "uart0_DATA_reg");
    super.new(name, 32, UVM_NO_COVERAGE);
  endfunction
  virtual function void build();
    RX = uvm_reg_field::type_id::create("RX");
    RX.configure(this, 8, 0, "RW", 0, 0, 1, 1, 0);
  endfunction
endclass

class uart0_INT_reg extends uvm_reg;
  `uvm_object_utils(uart0_INT_reg)
  rand uvm_reg_field IRQ;
  rand uvm_reg_field CNT;
  function new(string name = "uart0_INT_reg");
    super.new(name, 32, UVM_NO_COVERAGE);
  endfunction
  virtual function void build();
    IRQ = uvm_reg_field::type_id::create("IRQ");
    IRQ.configure(this, 1, 0, "RW", 0, 0, 1, 1, 0);
    CNT = uvm_reg_field::type_id::create("CNT");
    CNT.configure(this, 4, 4, "RW", 0, 0, 1, 1, 0);
  endfunction
endclass

